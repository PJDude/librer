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

"""Record export, repack, process, and deletion operations."""

from collections import deque

from core_base import *


class LibrerCoreRecordOpsMixin:
    def export_record(self,record,new_file_path):
        self.log.info(f'export {record.header.label} -> {new_file_path}')

        try:
            if not record.load_header_info():
                raise ValueError(f'cannot load detailed header information from {record.file_path}')
            exported_header=deepcopy(record.header)
            exported_header.history_stack.append((EXPORT_CODE,int(time()),new_file_path))

            if exported_header.data_format_version!=DATA_FORMAT_VERSION:
                if not getattr(record,'decompressed_filestructure',False) and not record.decompress_filestructure():
                    raise ValueError('cannot convert record filesystem to current format')
                if exported_header.items_cd and not getattr(record,'decompressed_customdata',False) and not record.decompress_customdata():
                    raise ValueError('cannot load record custom data for export')

                exported_header.data_format_version=DATA_FORMAT_VERSION
                exported_header.compression_time={}
                compression_level=exported_header.compression_level
                compressor=make_zstd_compressor(compression_level)

                def write_component(zip_file,component_name,data):
                    time_start=perf_counter()
                    serialized=packb(data)
                    compressed=compressor.compress(serialized)
                    zip_file.writestr(component_name,compressed)
                    exported_header.compression_time[component_name]=perf_counter()-time_start

                filesystem_data=filesystem_data_without_root({
                    component_name:getattr(record,attribute_name)
                    for component_name,attribute_name in record_data_components
                })
                with ZipFile(new_file_path,"w") as zip_file:
                    for component_name,_attribute_name in record_filesystem_components:
                        write_component(zip_file,component_name,filesystem_data[component_name])
                    if exported_header.items_cd:
                        write_component(zip_file,'cd_indexes',filesystem_data['cd_indexes'])
                        write_component(zip_file,'cd',record.customdata)
                    else:
                        exported_header.compression_time.pop('cd_indexes',None)
                        exported_header.compression_time['cd']=0

                    write_record_headers(zip_file,exported_header)
            else:
                with ZipFile(record.file_path,"r") as src_zip_file:
                    with ZipFile(new_file_path,"w") as zip_file:
                        copy_current_record_components(src_zip_file,zip_file,exported_header)
                        write_record_headers(zip_file,exported_header)
        except Exception as ex_ex:
            self.log.error(f'export error {ex_ex}')
            return str(ex_ex)

        return None

    def save_debug_components(self,record,directory):
        """Dump the raw components of record into directory for debugging."""
        self.log.info(f'save debug components {record.header.label} -> {directory}')
        try:
            record.save_debug_components(directory)
        except Exception as ex_ex:
            self.log.error(f'save debug components error {ex_ex}')
            return str(ex_ex)

        return None

    def repack_record(self,record,new_label,new_compression,keep_cd,update_callback,group=None,progress_callback=None):
        self.log.info(f'repack_record {record.header.label}->{new_label},{new_compression},{keep_cd}')
        progress_callback=progress_callback or (lambda message: None)

        messages = []
        new_file_path=path_join(
            self.db_dir,
            make_record_filename(new_label,'repack',self.db_dir),
        )
        new_record=None
        cache_added=False
        filesystem_was_loaded=bool(getattr(record,'decompressed_filestructure',False))
        customdata_was_loaded=bool(getattr(record,'decompressed_customdata',False))
        try:
            progress_callback('Loading record for conversion')
            if not record.load_header_info():
                raise ValueError(f'cannot load detailed header information from {record.file_path}')
            if not getattr(record,'decompressed_filestructure',False):
                progress_callback('Decompressing filesystem')
                if not record.decompress_filestructure():
                    raise ValueError(f'cannot load filesystem from {record.file_path}')
            if keep_cd and record.header.items_cd and not getattr(record,'decompressed_customdata',False):
                progress_callback('Decompressing custom data')
                if not record.decompress_customdata():
                    raise ValueError(f'cannot load custom data from {record.file_path}')

            fs_names=tuple(record.fs_names)
            fs_codes=list(record.fs_codes)
            fs_sizes=tuple(record.fs_sizes)
            fs_times=tuple(record.fs_times)
            cd_indexes=dict(record.cd_indexes)
            fs_parents=tuple(record.fs_parents)
            component_lengths={len(values) for values in (fs_names,fs_codes,fs_sizes,fs_times,fs_parents)}
            if len(component_lengths)!=1:
                raise ValueError('filesystem components have inconsistent lengths')
            had_custom_data=bool(record.header.items_cd or any(LUT_decode[code][4] for code in fs_codes))

            new_header=deepcopy(record.header)
            new_header.label=new_label
            new_header.compression_level=new_compression
            new_header.data_format_version=DATA_FORMAT_VERSION
            new_header.items_names=len(set(fs_names[1:]))
            new_header.history_stack.append((REPACK_CODE,int(time()),record.header.label,record.header.compression_level,bool(keep_cd)))

            customdata=tuple(record.customdata) if keep_cd else ()
            if keep_cd and record.header.items_cd and len(customdata)!=record.header.items_cd:
                raise ValueError('custom data count does not match record header')
            if not keep_cd:
                for index,code in enumerate(fs_codes):
                    flags=list(LUT_decode[code])
                    flags[4]=False  # has custom data
                    flags[6]=False  # extraction succeeded
                    flags[7]=False  # extraction aborted
                    flags[8]=False  # extraction returned no data
                    fs_codes[index]=LUT_encode[tuple(flags)]
                cd_indexes.clear()

                new_header.items_cd=0
                if had_custom_data:
                    new_header.cde_list=[]
                    new_header.files_cde_size=0
                    new_header.files_cde_size_sum=0
                    new_header.files_cde_quant=0
                    new_header.files_cde_quant_sum=0
                    new_header.files_cde_errors_quant={}
                    new_header.cde_errors_quant_all=0
                    new_header.cde_stats_size={}
                    new_header.cde_stats_uniq={}
                    new_header.cde_stats_refs={}
                    new_header.cde_stats_time={}
                    new_header.cde_stats_time_all=0
            else:
                new_header.items_cd=len(customdata)

            new_header.compression_time={}
            compressor=make_zstd_compressor(new_compression)
            def write_component(zip_file,component_name,data):
                progress_callback(f'Serializing {component_name} ...')
                self.info_line=f'Serializing {component_name} ...'
                time_start=perf_counter()
                serialized=packb(data)
                progress_callback(f'Compressing {component_name} — {bytes_to_str(len(serialized))}')
                self.info_line=f'Compressing {component_name} — {bytes_to_str(len(serialized))}'
                compressed=compressor.compress(serialized)
                zip_file.writestr(component_name,compressed)
                new_header.compression_time[component_name]=perf_counter()-time_start

            with ZipFile(new_file_path,"w") as zip_file:
                filesystem_data=filesystem_data_without_root({
                    'names':fs_names,
                    'codes':tuple(fs_codes),
                    'sizes':fs_sizes,
                    'mtimes':fs_times,
                    'parents':fs_parents,
                    'cd_indexes':cd_indexes,
                })
                for component_name in record_data_fields:
                    if component_name=='cd_indexes' and not customdata:
                        continue
                    write_component(zip_file,component_name,filesystem_data[component_name])

                if customdata:
                    write_component(zip_file,'cd',customdata)
                else:
                    new_header.compression_time['cd']=0

                write_record_headers(zip_file,new_header)

            progress_callback('Adding record to repository')
            new_record=self.create()
            if res:=new_record.load(new_file_path):
                self.records.discard(new_record)
                new_record=None
                os_remove(new_file_path)
                messages.append(str(res))
            else:
                if group:
                    self.assign_new_group(new_record,group)
                cache_added=self._cache_record_header(new_record)
                update_callback(new_record)

        except Exception as ex_in:
            message = f"repack of '{record.file_path}'\nerror: {ex_in}"
            self.log.error(message)
            messages.append(message)

            if new_record is not None:
                self.records.discard(new_record)
            try:
                os_remove(new_file_path)
            except Exception as ex_de:
                if getattr(ex_de,'errno',None)==2:
                    if cache_added:
                        self._remove_record_header_cache(basename(new_file_path))
                else:
                    self.log.warning(f'removing incomplete repack failed: {ex_de}')
            else:
                if cache_added:
                    self._remove_record_header_cache(basename(new_file_path))
        finally:
            if not filesystem_was_loaded and getattr(record,'decompressed_filestructure',False):
                try:
                    record.unload_filestructure()
                    for attribute_name in record_data_attributes:
                        if hasattr(record,attribute_name):
                            delattr(record,attribute_name)
                    if hasattr(record,'fs_children'):
                        delattr(record,'fs_children')
                except Exception as unload_error:
                    self.log.warning(f'unloading source filesystem after repack failed: {unload_error}')
            if not customdata_was_loaded and getattr(record,'decompressed_customdata',False):
                try:
                    record.unload_customdata()
                except Exception as unload_error:
                    self.log.warning(f'unloading source custom data after repack failed: {unload_error}')

        return messages

    def abort(self):
        #print('core abort')
        self.abort_action = True

    def abort_single(self):
        #print('core abort single')
        self.abort_action_single = True

    def threaded_read_records(self,load_errors):
        self.log.info('read_records: %s',self.db_dir)
        self.records_to_show=deque()
        self_records_to_show_append=self.records_to_show.append

        info_curr_quant = 0
        info_curr_size = 0
        header_cache_hits=0
        header_cache_fallbacks=0

        self_create=self.create
        for file_name,size in sorted(self.record_files_list):
            if self.abort_action:
                break

            self.log.info('db:%s',file_name)
            self.info_line = f'loading {file_name}'

            info_curr_quant+=1
            info_curr_size+=size
            new_record = self_create(update_sorted=False)
            file_path=path_join(self.db_dir,file_name)
            cached_header=self.record_header_cache.get(file_name)
            try:
                file_stat=stat(file_path)
            except OSError:
                file_stat=None
            if cached_header and file_stat is None:
                self.log.info(
                    'discarding record header cache entry for %s: record is unavailable',
                    file_name,
                )
                self.record_header_cache.pop(file_name,None)
                cached_header=None
            elif cached_header:
                cached_signature={
                    key:cached_header[key]
                    for key in ('mtime_ns','ctime_ns','file_id','record_size')
                }
                current_signature=record_header_cache_stat_data(file_stat)
                if current_signature!=cached_signature:
                    changed_fields=tuple(
                        key
                        for key in cached_signature
                        if cached_signature[key]!=current_signature[key]
                    )
                    self.log.info(
                        'discarding stale record header cache entry for %s; '
                        'changed fields: %s',
                        file_name,
                        ', '.join(changed_fields),
                    )
                    self.record_header_cache.pop(file_name,None)
                    cached_header=None

            load_error=new_record.load(file_path,header_cache=cached_header)
            if cached_header and not new_record._loaded_header_from_cache:
                header_cache_fallbacks+=1
                self.log.info(
                    'record header cache rejected for %s; loaded from record: %s',
                    file_name,
                    new_record._header_cache_rejection or 'cache entry was not accepted',
                )
            if load_error:
                self.log.warning(f'removing (3): {file_name=}')
                self.records.remove(new_record)
                self.record_header_cache.pop(file_name,None)
                load_errors.append(load_error)
            else:
                header_cache_hits+=new_record._loaded_header_from_cache
                try:
                    loaded_stat=stat(file_path)
                except OSError:
                    loaded_stat=None
                if (
                    file_stat is not None
                    and loaded_stat is not None
                    and record_header_cache_stat_data(loaded_stat)==record_header_cache_stat_data(file_stat)
                ):
                    new_record.header.record_size=loaded_stat.st_size
                    try:
                        cached_header_data=record_header_cache_data(new_record)
                    except Exception as cache_error:
                        self.log.warning(
                            'cannot build record header cache entry for %s: %s',
                            file_name,
                            cache_error,
                        )
                        self.record_header_cache.pop(file_name,None)
                    else:
                        self.record_header_cache[file_name]={
                            **record_header_cache_stat_data(loaded_stat),
                            'version':new_record.header.data_format_version,
                            **cached_header_data,
                        }
                else:
                    self.log.info(
                        'not caching header for %s because the record changed while loading',
                        file_name,
                    )
                    self.record_header_cache.pop(file_name,None)
                self_records_to_show_append( (new_record,info_curr_quant,info_curr_size,file_name) )
        self.update_sorted()
        self.log.info(
            'record header cache used for %d of %d records; %d cached entries fell back to record reads',
            header_cache_hits,
            info_curr_quant,
            header_cache_fallbacks,
        )
        self._write_record_header_cache()

    def search_results_clean(self):
        for record in self.records:
            record.search_results_clean()

    def delete_record(self,record):
        file_path = record.file_path
        file_name = record.file_name

        self.records.remove(record)
        self.remove_record_from_group(record)

        if file_name in self.aliases:
            del self.aliases[file_name]
            #print('removed from aliases')

        self.log.info('removing file to trash:%s',file_path)
        try:
            send2trash_delete(file_path)
        except Exception as e:
            self.log.error(f'removing file to trash failed:{e}. Deleting permanently.')
            try:
                os_remove(file_path)
            except Exception as e2:
                self.log.error(f'deleting permanently failed:{e2}.')

        self._remove_record_header_cache(file_name)
        self.write_repo_info()

        del record
        self.update_sorted()
        return file_path
