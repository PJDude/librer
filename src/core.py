#!/usr/bin/python3

####################################################################################
#
#  Copyright (c) 2023-2026 Piotr Jochymek
#
#  MIT License
#
#  Permission is hereby granted, free of charge, to any person obtaining a copy
#  of this software and associated documentation files (the "Software"), to deal
#  in the Software without restriction, including without limitation the rights
#  to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
#  copies of the Software, and to permit persons to whom the Software is
#  furnished to do so, subject to the following conditions:
#
#  The above copyright notice and this permission notice shall be included in all
#  copies or substantial portions of the Software.
#
#  THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
#  IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
#  FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
#  AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
#  LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
#  OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
#  SOFTWARE.
#
####################################################################################

from core_base import *
from core_record import LibrerRecord
from core_import_data import LibrerCoreImportDataMixin
from core_import import LibrerCoreImportMixin
from core_record_ops import LibrerCoreRecordOpsMixin
from core_search import LibrerCoreSearchMixin

class LibrerCore(LibrerCoreImportDataMixin, LibrerCoreImportMixin, LibrerCoreRecordOpsMixin, LibrerCoreSearchMixin):
    records = set()

    def __init__(self,db_dir,record_exe,log):
        self.records = set()
        self.db_dir = db_dir
        self.record_exe = record_exe
        self.log=log
        self.info_line = 'init'

        self.records_to_show=[]
        self.abort_action=False
        self.abort_action_single=False
        self.search_record_nr=0

        self.find_res_quant = 0
        self.records_perc_info = 0

        self.records_sorted = []
        self.groups=defaultdict(set)
        self.aliases={}

        self.wii_import_known_disk_names_len = 0
        self.wii_import_files_counter = 0
        self.wii_import_folders_counter = 0
        self.wii_import_space = 0

    def update_sorted(self):
        self.records_sorted = sorted(self.records,key = lambda x : x.header.creation_time)

    def create(self,label='',scan_path=''):
        new_record = LibrerRecord(label=label,scan_path=scan_path)
        new_record.db_dir = self.db_dir

        self.records.add(new_record)
        self.update_sorted()
        return new_record

    def write_repo_info(self):
        #print(f'write_repo_info:{self.groups}')
        #self.groups_file_path = self.db_dir + sep + REPOS_INFO_FILE_OLD
        groups_file_path = self.db_dir + sep + REPOS_INFO_FILE

        compressor = ZstdCompressor(level=9,threads=-1)
        compressor_compress = compressor.compress

        with ZipFile(groups_file_path, "w") as zip_file:
            #zip_file.writestr('groups',compressor_compress(dumps(self.groups)))
            groups_listed={group:list(group_set) for group,group_set in self.groups.items()}

            zip_file.writestr('groups',compressor_compress(packb(groups_listed)))
            #zip_file.writestr('aliases',compressor_compress(dumps(self.aliases)))
            zip_file.writestr('aliases',compressor_compress(packb(self.aliases)))

    def record_info_alias_wrapper(self,record,orginfo):
        if record.file_name in self.aliases:
            label='record alias'
            colon_column=next(
                (line.index(':') for line in orginfo.splitlines() if ':' in line),
                32,
            )
            alias_line=f'{label:<{colon_column}}: {self.aliases[record.file_name]}'
            return alias_line+'\n\n'+orginfo

        return orginfo

    def get_record_alias(self,record):
        try:
            return self.aliases[record.file_name]
        except:
            return None

    def get_record_name(self,record):
        try:
            return self.aliases[record.file_name]
        except:
            return record.header.label

    def alias_record_name(self,record,alias):
        self.aliases[record.file_name]=alias
        self.write_repo_info()

    def rename_group(self,group,rename):
        if rename in self.groups:
            return f"Group name '{rename}' already used"

        self.groups[rename]=self.groups[group]
        del self.groups[group]
        self.write_repo_info()
        return None

    def create_new_group(self,group,callback):
        if group in self.groups:
            return f"Group name '{group}' already used"

        self.groups[group]=set()
        callback(group)
        self.write_repo_info()
        return None

    def get_records_of_group(self,group):
        res = []
        for key_group,filenames in self.groups.items():
            if key_group==group:
                for file_name in filenames:
                    for record in self.records:
                        if record.file_name == file_name:
                            res.append(record)
        return res

    def remove_group(self, group):
        try:
            del self.groups[group]
            #print('remove_group:',group)
            self.write_repo_info()
        except :
            pass

    def get_record_group(self, record):
        try:
            for group,group_set in self.groups.items():
                if record.file_name in group_set:
                    return group
            return None
        except:
            return None

    def assign_new_group(self,record,group):
        filename = record.file_name

        try:
            current = self.get_record_group(record)

            if current:
                self.groups[current].remove(filename)

            self.groups[group].add(filename)
            self.write_repo_info()
            return None
        except Exception as e:
            return str(e)

    def remove_record_from_group(self,record):
        try:
            current = self.get_record_group(record)

            if current:
                filename = record.file_name
                self.groups[current].remove(filename)

            self.write_repo_info()
            return None
        except Exception as e:
            return str(e)

    def read_records_pre(self):
        groups_file_path_old = self.db_dir + sep + REPOS_INFO_FILE_OLD
        for filename,func,old in ((REPOS_INFO_FILE,unpackb,0),(REPOS_INFO_FILE_OLD,loads,1)):
            groups_file_path = self.db_dir + sep + filename

            try:
                with ZipFile(groups_file_path, "r") as zip_file:
                    decompressor_decompress = ZstdDecompressor().decompress
                    zip_file_read = zip_file.read
                    groups_listed = func( decompressor_decompress(zip_file_read('groups')) )
                    self.groups={group:set(group_list) for group,group_list in groups_listed.items()}
                    print(f'groups from:{filename} loaded:{self.groups}')

                    self.aliases = func( decompressor_decompress(zip_file_read('aliases')) )
                    print(f'aliases from:{filename} loaded:{self.aliases}')
            except Exception as e:
                print(f'groups scan from:{filename} error:{e}')
            else:
                if old:
                    print(f'migration to {REPOS_INFO_FILE} - done.')
                    self.write_repo_info()
                    send2trash_delete(groups_file_path_old)
                else:
                    print(f'load from {filename} - done.')
                break

        try:
            with scandir(self.db_dir) as res:
                size_sum=0
                self.record_files_list=[]
                self_record_files_list_append=self.record_files_list.append
                for entry in res:
                    filename = entry.name
                    if filename.endswith('.dat') and filename != REPOS_INFO_FILE_OLD and filename != REPOS_INFO_FILE:
                        try:
                            stat_res = stat(entry)
                            size = int(stat_res.st_size)
                        except Exception as e:
                            print('record stat error:%s' % e )
                            continue

                        size_sum+=size
                        self_record_files_list_append( (filename,size) )
                quant_sum=len(self.record_files_list)
            return (quant_sum,size_sum)
        except Exception as e:
            self.log.error('list read error:%s' % e )
            return (0,0)
