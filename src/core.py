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
from tempfile import NamedTemporaryFile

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

    def _log_repo_info_error(self,message):
        try:
            self.log.error(message)
        except Exception:
            print(message)

    def _log_repo_info_info(self,message):
        try:
            self.log.info(message)
        except Exception:
            print(message)

    @staticmethod
    def _normalize_repo_info(groups_data,aliases_data):
        if not isinstance(groups_data,dict):
            raise ValueError('repository groups must be a JSON object')
        if not isinstance(aliases_data,dict):
            raise ValueError('repository aliases must be a JSON object')

        groups={}
        for group,filenames in groups_data.items():
            if not isinstance(group,str) or not isinstance(filenames,(list,tuple,set)):
                raise ValueError('invalid repository group entry')
            if any(not isinstance(filename,str) for filename in filenames):
                raise ValueError(f'invalid record filename in group {group!r}')
            groups[group]=set(filenames)

        aliases={}
        for filename,alias in aliases_data.items():
            if not isinstance(filename,str) or not isinstance(alias,str):
                raise ValueError('invalid repository alias entry')
            aliases[filename]=alias

        return groups,aliases

    def _read_legacy_repo_info(self,groups_file_path,old_pickle_format=False):
        with ZipFile(groups_file_path,"r") as zip_file:
            decompressor_decompress=ZstdDecompressor().decompress
            decode=loads if old_pickle_format else unpackb
            groups_data=decode(decompressor_decompress(zip_file.read('groups')))
            aliases_data=decode(decompressor_decompress(zip_file.read('aliases')))
        return self._normalize_repo_info(groups_data,aliases_data)

    def _read_repo_info_json(self,groups_file_path):
        with open(groups_file_path,'r',encoding='utf-8') as file:
            data=json_loads(file.read())
        if not isinstance(data,dict):
            raise ValueError('repository info JSON must contain an object')
        version=data.get('format_version',1)
        if type(version) is not int or version!=1:
            raise ValueError(f'unsupported repository info format version: {version!r}')
        if 'groups' not in data or 'aliases' not in data:
            raise ValueError('repository info JSON is missing groups or aliases')
        return self._normalize_repo_info(data['groups'],data['aliases'])

    def write_repo_info(self):
        groups_file_path=path_join(self.db_dir,REPOS_INFO_FILE)
        temporary_path=None
        try:
            data={
                'format_version':1,
                'groups':{
                    group:sorted(filenames)
                    for group,filenames in sorted(self.groups.items())
                },
                'aliases':dict(sorted(self.aliases.items())),
            }
            with NamedTemporaryFile(
                mode='w',
                encoding='utf-8',
                newline='\n',
                dir=self.db_dir,
                prefix=f'.{REPOS_INFO_FILE}.',
                suffix='.tmp',
                delete=False,
            ) as file:
                temporary_path=file.name
                file.write(json_dumps(data,ensure_ascii=False,indent=2,sort_keys=True))
                file.write('\n')
            os_replace(temporary_path,groups_file_path)
            return None
        except Exception as e:
            if temporary_path:
                try:
                    os_remove(temporary_path)
                except OSError:
                    pass
            error_message=f'cannot write {REPOS_INFO_FILE}: {e}'
            self._log_repo_info_error(error_message)
            return error_message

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
        filename=record.file_name
        previous_alias=self.aliases.get(filename)
        had_alias=filename in self.aliases
        self.aliases[filename]=alias
        error=self.write_repo_info()
        if error:
            if had_alias:
                self.aliases[filename]=previous_alias
            else:
                self.aliases.pop(filename,None)
        return error

    def rename_group(self,group,rename):
        if rename in self.groups:
            return f"Group name '{rename}' already used"
        if group not in self.groups:
            return f"Group '{group}' no longer exists"

        group_contents=self.groups.pop(group)
        self.groups[rename]=group_contents
        error=self.write_repo_info()
        if error:
            del self.groups[rename]
            self.groups[group]=group_contents
            return error
        return None

    def create_new_group(self,group,callback):
        if group in self.groups:
            return f"Group name '{group}' already used"

        self.groups[group]=set()
        error=self.write_repo_info()
        if error:
            del self.groups[group]
            return error
        callback(group)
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
        group_contents=self.groups.pop(group,None)
        if group_contents is None:
            return f"Group '{group}' no longer exists"
        error=self.write_repo_info()
        if error:
            self.groups[group]=group_contents
            return error
        return None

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
        if group not in self.groups:
            return f"Group '{group}' no longer exists"

        try:
            current = self.get_record_group(record)

            if current:
                self.groups[current].remove(filename)

            self.groups[group].add(filename)
            error=self.write_repo_info()
            if error:
                self.groups[group].discard(filename)
                if current:
                    self.groups[current].add(filename)
                return error
            return None
        except Exception as e:
            return str(e)

    def remove_record_from_group(self,record):
        try:
            current = self.get_record_group(record)

            if current:
                filename = record.file_name
                self.groups[current].remove(filename)

            error=self.write_repo_info()
            if error:
                if current:
                    self.groups[current].add(record.file_name)
                return error
            return None
        except Exception as e:
            return str(e)

    def read_records_pre(self):
        groups_file_path_old=path_join(self.db_dir,REPOS_INFO_FILE_OLD)
        groups_file_path_legacy=path_join(self.db_dir,REPOS_INFO_FILE_LEGACY)
        groups_file_path=path_join(self.db_dir,REPOS_INFO_FILE)
        self.groups=defaultdict(set)
        self.aliases={}
        repo_info_loaded=False

        if path_exists(groups_file_path):
            try:
                groups,aliases=self._read_repo_info_json(groups_file_path)
            except Exception as json_error:
                self._log_repo_info_error(f'cannot read {REPOS_INFO_FILE}: {json_error}')
            else:
                self.groups=groups
                self.aliases=aliases
                repo_info_loaded=True

        if not repo_info_loaded and path_exists(groups_file_path_legacy):
            try:
                groups,aliases=self._read_repo_info_json(groups_file_path_legacy)
            except Exception as json_error:
                try:
                    groups,aliases=self._read_legacy_repo_info(groups_file_path_legacy)
                except Exception as legacy_error:
                    self._log_repo_info_error(
                        f'cannot read {REPOS_INFO_FILE_LEGACY} as JSON or legacy data: '
                        f'{json_error}; {legacy_error}'
                    )
                else:
                    repo_info_loaded=True
                    self.groups=groups
                    self.aliases=aliases
            else:
                repo_info_loaded=True
                self.groups=groups
                self.aliases=aliases

            if repo_info_loaded:
                migration_error=self.write_repo_info()
                if migration_error is None:
                    try:
                        send2trash_delete(groups_file_path_legacy)
                    except Exception as e:
                        self._log_repo_info_error(
                            f'cannot remove migrated {REPOS_INFO_FILE_LEGACY}: {e}'
                        )

        if not repo_info_loaded and path_exists(groups_file_path_old):
            try:
                groups,aliases=self._read_legacy_repo_info(
                    groups_file_path_old,
                    old_pickle_format=True,
                )
            except Exception as e:
                self._log_repo_info_error(f'cannot read {REPOS_INFO_FILE_OLD}: {e}')
            else:
                self.groups=groups
                self.aliases=aliases
                repo_info_loaded=True
                migration_error=self.write_repo_info()
                if migration_error is None:
                    try:
                        send2trash_delete(groups_file_path_old)
                    except Exception as e:
                        self._log_repo_info_error(
                            f'cannot remove migrated {REPOS_INFO_FILE_OLD}: {e}'
                        )

        try:
            with scandir(self.db_dir) as res:
                size_sum=0
                self.record_files_list=[]
                self_record_files_list_append=self.record_files_list.append
                for entry in res:
                    filename = entry.name
                    filename_lower=filename.casefold()
                    if filename_lower.endswith(RECORD_FILE_EXTENSION):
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
