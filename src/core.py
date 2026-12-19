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
from collections import deque

RECORD_HEADER_CACHE_FILE='librer.cache'
RECORD_HEADER_CACHE_JSON_FILE='librer.cache.json'

class LibrerCore(LibrerCoreImportDataMixin, LibrerCoreImportMixin, LibrerCoreRecordOpsMixin, LibrerCoreSearchMixin):
    records = set()

    def __init__(self,db_dir,record_exe,log):
        self.records = set()
        self.db_dir = db_dir
        self.record_exe = record_exe
        self.log=log
        self.info_line = 'init'

        self.records_to_show=deque()
        self.record_header_cache={}
        self.record_files_signature={}
        self.record_header_cache_needs_rewrite=False
        self.record_files_list=[]
        self.abort_action=False
        self.abort_action_single=False
        self.stage=0
        self.stdout_info_line_current=''
        self.stdout_compression_component=''
        self.stdout_compression_total_bytes=0
        self.import_record_paths=[]
        self.import_record_count=0
        self.import_records_expected=None
        self.import_error=None
        self.import_aborted=False
        self.import_done_received=False
        self.import_progress_current=0
        self.import_progress_total=0
        self.import_progress_file=''
        self.import_parse_file_index=0
        self.import_parse_file_count=0
        self.import_parse_file_name=''
        self.import_parse_current_bytes=0
        self.import_parse_total_bytes=0
        self.search_record_nr=0

        self.search_res_quant = 0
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

    def create(self,label='',scan_path='',update_sorted=True):
        new_record = LibrerRecord(label=label,scan_path=scan_path)
        new_record.db_dir = self.db_dir

        self.records.add(new_record)
        if update_sorted:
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

    def _read_record_header_cache(self):
        cache_path=path_join(self.db_dir,RECORD_HEADER_CACHE_FILE)
        self.record_header_cache_needs_rewrite=False
        if not path_exists(cache_path):
            self.log.debug('record header cache not found')
            return {}
        try:
            with open(cache_path,'rb') as cache_file:
                cache_data=unpackb(
                    ZstdDecompressor().decompress(cache_file.read()),
                    strict_map_key=False,
                )
            if (
                not isinstance(cache_data,dict)
                or not isinstance(cache_data.get('records'),dict)
            ):
                raise ValueError('unsupported or invalid record header cache')

            records={}
            invalid_entries=0
            for file_name,entry in cache_data['records'].items():
                if (
                    isinstance(file_name,str)
                    and isinstance(entry,dict)
                    and type(entry.get('mtime_ns')) is int
                    and type(entry.get('ctime_ns')) is int
                    and type(entry.get('file_id')) is int
                    and isinstance(entry.get('version'),str)
                    and isinstance(entry.get('header'),dict)
                    and 'header' not in entry['header']
                    and type(entry.get('record_size')) is int
                    and entry['record_size']>=0
                    and type(entry.get('cd_size')) is int
                    and entry['cd_size']>=-1
                    and type(entry.get('cd_refs')) is int
                    and entry['cd_refs']>=-1
                ):
                    cached_entry={
                        'mtime_ns':entry['mtime_ns'],
                        'ctime_ns':entry['ctime_ns'],
                        'file_id':entry['file_id'],
                        'version':entry['version'],
                        'header':entry['header'],
                        'record_size':entry['record_size'],
                        'cd_size':entry['cd_size'],
                        'cd_refs':entry['cd_refs'],
                    }
                    records[file_name]=cached_entry
                else:
                    invalid_entries+=1
                    self.log.debug('skipping invalid record header cache entry %r',file_name)
            self.log.info(
                'read record header cache: %d valid entries, %d invalid entries skipped',
                len(records),
                invalid_entries,
            )
            self.record_header_cache_needs_rewrite=invalid_entries>0
            return records
        except Exception as e:
            self.record_header_cache_needs_rewrite=True
            self.log.warning('cannot read record header cache %s: %s',cache_path,e)
            return {}

    def _write_record_header_cache(self):
        cache_path=path_join(self.db_dir,RECORD_HEADER_CACHE_FILE)
        temporary_path=None
        try:
            candidate_count=len(self.record_header_cache)
            existing_files={file_name for file_name,_ in self.record_files_list}
            records={}
            pruned_missing_records=0
            pruned_invalid_entries=0
            pruned_unavailable_files=0
            pruned_changed_files=0
            for file_name,entry in self.record_header_cache.items():
                if file_name not in existing_files:
                    pruned_missing_records+=1
                    continue
                if (
                    not isinstance(entry,dict)
                    or type(entry.get('mtime_ns')) is not int
                    or type(entry.get('ctime_ns')) is not int
                    or type(entry.get('file_id')) is not int
                    or not isinstance(entry.get('version'),str)
                    or not isinstance(entry.get('header'),dict)
                    or type(entry.get('record_size')) is not int
                    or entry['record_size']<0
                    or type(entry.get('cd_size')) is not int
                    or entry['cd_size'] < -1
                    or type(entry.get('cd_refs')) is not int
                    or entry['cd_refs'] < -1
                ):
                    pruned_invalid_entries+=1
                    self.log.debug('pruning invalid record header cache entry %r',file_name)
                    continue
                try:
                    current_stat=stat(path_join(self.db_dir,file_name))
                except OSError:
                    pruned_unavailable_files+=1
                    self.log.debug('pruning unavailable record header cache entry %s',file_name)
                    continue
                entry_signature={
                    key:entry[key]
                    for key in ('mtime_ns','ctime_ns','file_id','record_size')
                }
                current_signature=record_header_cache_stat_data(current_stat)
                if current_signature!=entry_signature:
                    pruned_changed_files+=1
                    changed_fields=tuple(
                        key
                        for key in entry_signature
                        if entry_signature[key]!=current_signature[key]
                    )
                    self.log.debug(
                        'pruning stale record header cache entry %s; changed fields: %s',
                        file_name,
                        ', '.join(changed_fields),
                    )
                    continue
                records[file_name]=entry

            packed_cache=packb({
                'records':records,
            })
            compressed_cache=ZstdCompressor().compress(packed_cache)
            with NamedTemporaryFile(
                mode='wb',
                dir=self.db_dir,
                prefix=f'.{RECORD_HEADER_CACHE_FILE}.',
                suffix='.tmp',
                delete=False,
            ) as cache_file:
                temporary_path=cache_file.name
                cache_file.write(compressed_cache)
            os_replace(temporary_path,cache_path)
            self.record_header_cache=records
            self.record_header_cache_needs_rewrite=False
            self.log.info(
                'wrote record header cache: %d entries; pruned %d '
                '(missing=%d invalid=%d unavailable=%d changed=%d)',
                len(records),
                candidate_count-len(records),
                pruned_missing_records,
                pruned_invalid_entries,
                pruned_unavailable_files,
                pruned_changed_files,
            )
            debug_cache_enabled=environ.get(
                'LIBRER_SAVE_DIAGNOSTIC_ARCHIVES',
                '',
            ).strip().lower() in ('1','true','yes','on')
            if debug_cache_enabled:
                json_temporary_path=None
                json_cache_path=path_join(self.db_dir,RECORD_HEADER_CACHE_JSON_FILE)
                try:
                    with NamedTemporaryFile(
                        mode='w',
                        encoding='utf-8',
                        newline='\n',
                        dir=self.db_dir,
                        prefix=f'.{RECORD_HEADER_CACHE_JSON_FILE}.',
                        suffix='.tmp',
                        delete=False,
                    ) as json_cache_file:
                        json_temporary_path=json_cache_file.name
                        json_cache_file.write(json_dumps(
                            {
                                'records':records,
                            },
                            ensure_ascii=False,
                            indent=2,
                            default=str,
                        ))
                        json_cache_file.write('\n')
                    os_replace(json_temporary_path,json_cache_path)
                    self.log.debug('wrote readable record header cache to %s',json_cache_path)
                except Exception as json_error:
                    if json_temporary_path:
                        try:
                            os_remove(json_temporary_path)
                        except OSError:
                            pass
                    self.log.warning(
                        'cannot write readable record header cache %s: %s',
                        json_cache_path,
                        json_error,
                    )
        except Exception as e:
            if temporary_path:
                try:
                    os_remove(temporary_path)
                except OSError:
                    pass
            self.log.warning('cannot write record header cache %s: %s',cache_path,e)

    def _cache_record_header(self,record,persist=True):
        try:
            record_stat=stat(record.file_path)
        except OSError as e:
            self.log.warning('cannot stat record for header cache %s: %s',record.file_path,e)
            self.record_header_cache.pop(record.file_name,None)
            self.record_files_signature.pop(record.file_name,None)
            if persist:
                self._write_record_header_cache()
                self.write_repo_info()
            return False

        file_name=record.file_name
        record.header.record_size=record_stat.st_size
        file_sizes=dict(self.record_files_list)
        new_record_file=file_name not in file_sizes
        file_sizes[file_name]=record_stat.st_size
        self.record_files_list=sorted(file_sizes.items())
        self.record_files_signature[file_name]=record_header_cache_stat_data(record_stat)
        try:
            cached_header_data=record_header_cache_data(record)
        except Exception as cache_error:
            self.log.warning(
                'cannot build record header cache entry for %s: %s',
                file_name,
                cache_error,
            )
            self.record_header_cache.pop(file_name,None)
            if persist:
                self._write_record_header_cache()
                if new_record_file:
                    self.write_repo_info()
            return False
        self.record_header_cache[file_name]={
            **record_header_cache_stat_data(record_stat),
            'version':record.header.data_format_version,
            **cached_header_data,
        }
        self.log.debug('updated in-memory record header cache for %s',file_name)
        if persist:
            self._write_record_header_cache()
            if new_record_file:
                self.write_repo_info()
        return True

    def _remove_record_header_cache(self,file_name,persist=True):
        had_entry=file_name in self.record_header_cache
        self.record_header_cache.pop(file_name,None)
        self.record_files_signature.pop(file_name,None)
        self.record_files_list=[
            (cached_name,size)
            for cached_name,size in self.record_files_list
            if cached_name!=file_name
        ]
        if had_entry:
            self.log.info('removed record header cache entry for %s',file_name)
        if persist:
            self._write_record_header_cache()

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
        ungrouped_data=data.get('ungrouped',[])
        if (
            not isinstance(ungrouped_data,list)
            or any(not isinstance(filename,str) for filename in ungrouped_data)
        ):
            raise ValueError('repository ungrouped records must be a JSON array of filenames')
        return self._normalize_repo_info(data['groups'],data['aliases'])

    def write_repo_info(self):
        groups_file_path=path_join(self.db_dir,REPOS_INFO_FILE)
        temporary_path=None
        try:
            with scandir(self.db_dir) as entries:
                record_filenames={
                    entry.name
                    for entry in entries
                    if entry.name.casefold().endswith(RECORD_FILE_EXTENSION)
                }

            groups_data={}
            grouped_filenames=set()
            for group,filenames in sorted(self.groups.items()):
                group_filenames=set(filenames) & record_filenames
                groups_data[group]=sorted(group_filenames)
                grouped_filenames.update(group_filenames)

            data={
                'format_version':1,
                'groups':groups_data,
                'ungrouped':sorted(record_filenames-grouped_filenames),
                'aliases':dict(sorted(self.aliases.items())),
            }
            serialized_data=json_dumps(data,ensure_ascii=False,indent=2,sort_keys=True)+'\n'
            try:
                with open(groups_file_path,'r',encoding='utf-8') as existing_file:
                    if existing_file.read()==serialized_data:
                        return None
            except FileNotFoundError:
                pass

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
                file.write(serialized_data)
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
                self.record_files_signature={}
                self_record_files_list_append=self.record_files_list.append
                for entry in res:
                    filename = entry.name
                    filename_lower=filename.casefold()
                    if filename_lower.endswith(RECORD_FILE_EXTENSION):
                        try:
                            stat_res = stat(entry)
                            size = int(stat_res.st_size)
                        except Exception as e:
                            self.log.warning('record stat error for %s: %s',filename,e)
                            continue

                        size_sum+=size
                        self_record_files_list_append( (filename,size) )
                        self.record_files_signature[filename]=record_header_cache_stat_data(stat_res)
                quant_sum=len(self.record_files_list)
            cached_records=self._read_record_header_cache()
            valid_cached_records={}
            missing_record_entries=0
            changed_record_entries=0
            for file_name,entry in cached_records.items():
                current_signature=self.record_files_signature.get(file_name)
                if current_signature is None:
                    missing_record_entries+=1
                    self.log.debug(
                        'discarding record header cache entry for missing record %s',
                        file_name,
                    )
                elif {
                    key:entry[key]
                    for key in ('mtime_ns','ctime_ns','file_id','record_size')
                }!=current_signature:
                    changed_record_entries+=1
                    entry_signature={
                        key:entry[key]
                        for key in ('mtime_ns','ctime_ns','file_id','record_size')
                    }
                    changed_fields=tuple(
                        key
                        for key in entry_signature
                        if entry_signature[key]!=current_signature[key]
                    )
                    self.log.debug(
                        'discarding stale record header cache entry %s; changed fields: %s',
                        file_name,
                        ', '.join(changed_fields),
                    )
                else:
                    valid_cached_records[file_name]=entry
            self.record_header_cache=valid_cached_records
            stale_cache_entries=len(cached_records)-len(valid_cached_records)
            self.log.info(
                'record header cache validation: %d valid entries; %d stale '
                '(%d missing records, %d changed records); %d of %d records '
                'need a header read',
                len(valid_cached_records),
                len(cached_records)-len(valid_cached_records),
                missing_record_entries,
                changed_record_entries,
                quant_sum-len(valid_cached_records),
                quant_sum,
            )
            if stale_cache_entries or self.record_header_cache_needs_rewrite:
                self.log.info('persisting record header cache cleanup before record loading')
                self._write_record_header_cache()
            elif not self.record_files_list:
                self._write_record_header_cache()
            self.write_repo_info()
            return (quant_sum,size_sum)
        except Exception as e:
            self.log.error('list read error:%s' % e )
            return (0,0)
