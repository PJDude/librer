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

from core_base import *


class LibrerCoreRecordOpsMixin:
    def export_record(self,record,new_file_path):
        self.log.info(f'export {record.header.label} -> {new_file_path}')

        try:
            exported_header=deepcopy(record.header)
            exported_header.history_stack.append((EXPORT_CODE,int(time()),new_file_path))

            if exported_header.data_format_version!=DATA_FORMAT_VERSION:
                if not getattr(record,'decompressed_filestructure',False) and not record.decompress_filestructure():
                    raise ValueError('cannot convert record filesystem to current format')
                if exported_header.items_cd and not getattr(record,'decompressed_customdata',False) and not record.decompress_customdata():
                    raise ValueError('cannot load record custom data for export')

                exported_header.data_format_version=DATA_FORMAT_VERSION
                exported_header.zipinfo={}
                exported_header.compression_time={}
                compression_level=exported_header.compression_level

                def write_component(zip_file,component_name,data):
                    time_start=perf_counter()
                    serialized=packb(data)
                    compressed=ZstdCompressor(level=compression_level,threads=-1).compress(serialized)
                    zip_file.writestr(component_name,compressed)
                    exported_header.zipinfo[component_name]=(asizeof(compressed),asizeof(serialized),asizeof(data))
                    exported_header.compression_time[component_name]=perf_counter()-time_start

                with ZipFile(new_file_path,"w") as zip_file:
                    for component_name in record_data_fields:
                        write_component(zip_file,component_name,getattr(record,component_name))
                    if exported_header.items_cd:
                        write_component(zip_file,'customdata',record.customdata)
                    else:
                        exported_header.zipinfo['customdata']=(0,0,0)
                        exported_header.compression_time['customdata']=0

                    header_ser=packb(exported_header.__dict__)
                    header_size=asizeof(header_ser)
                    exported_header.zipinfo['header']=(header_size,header_size,asizeof(exported_header))
                    header_ser=packb(exported_header.__dict__)
                    zip_file.writestr('HEADER',header_ser)
            else:
                with ZipFile(record.file_path,"r") as src_zip_file:
                    with ZipFile(new_file_path,"w") as zip_file:
                        for component_name in record_data_fields:
                            zip_file.writestr(component_name,src_zip_file.read(component_name))
                        if exported_header.items_cd:
                            zip_file.writestr('customdata',src_zip_file.read('customdata'))
                        header_ser=packb(exported_header.__dict__)
                        zip_file.writestr('HEADER',header_ser)
        except Exception as ex_ex:
            self.log.error(f'export error {ex_ex}')
            return str(ex_ex)

        return None

    def repack_record(self,record,new_label,new_compression,keep_cd,update_callback,group=None):
        self.log.info(f'repack_record {record.header.label}->{new_label},{new_compression},{keep_cd}')

        messages = []
        new_file_path = sep.join([self.db_dir,f're.{int(time()*1000000)}{safe_filename(new_label)}.dat'])
        new_record=None
        filesystem_was_loaded=bool(getattr(record,'decompressed_filestructure',False))
        customdata_was_loaded=bool(getattr(record,'decompressed_customdata',False))
        try:
            if not getattr(record,'decompressed_filestructure',False) and not record.decompress_filestructure():
                raise ValueError(f'cannot load filesystem from {record.file_path}')
            if keep_cd and record.header.items_cd and not getattr(record,'decompressed_customdata',False):
                if not record.decompress_customdata():
                    raise ValueError(f'cannot load custom data from {record.file_path}')

            fs_names=tuple(record.fs_names)
            fs_codes=list(record.fs_codes)
            fs_sizes=tuple(record.fs_sizes)
            fs_times=tuple(record.fs_times)
            fs_cd_nrs=list(record.fs_cd_nrs)
            fs_parents=tuple(record.fs_parents)
            component_lengths={len(values) for values in (fs_names,fs_codes,fs_sizes,fs_times,fs_cd_nrs,fs_parents)}
            if len(component_lengths)!=1:
                raise ValueError('filesystem components have inconsistent lengths')

            new_header=deepcopy(record.header)
            new_header.label=new_label
            new_header.compression_level=new_compression
            new_header.data_format_version=DATA_FORMAT_VERSION
            new_header.references_names=max(0,len(fs_names)-1)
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
                    fs_cd_nrs[index]=None

                new_header.items_cd=0
                new_header.references_cd=0
                if record.header.items_cd or record.header.references_cd:
                    new_header.cde_list=[]
                    new_header.cde_size_extracted=0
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
                new_header.references_cd=sum(bool(LUT_decode[code][4]) for code in fs_codes)

            new_header.zipinfo={}
            new_header.compression_time={}
            def write_component(zip_file,component_name,data):
                self.info_line=f'Compressing {component_name} ({bytes_to_str(asizeof(data))})'
                time_start=perf_counter()
                serialized=packb(data)
                compressed=ZstdCompressor(level=new_compression,threads=-1).compress(serialized)
                zip_file.writestr(component_name,compressed)
                new_header.zipinfo[component_name]=(asizeof(compressed),asizeof(serialized),asizeof(data))
                new_header.compression_time[component_name]=perf_counter()-time_start

            with ZipFile(new_file_path,"w") as zip_file:
                for component_name,data in (
                    ('fs_names',fs_names),
                    ('fs_codes',tuple(fs_codes)),
                    ('fs_sizes',fs_sizes),
                    ('fs_times',fs_times),
                    ('fs_cd_nrs',tuple(fs_cd_nrs)),
                    ('fs_parents',fs_parents),
                ):
                    write_component(zip_file,component_name,data)

                if customdata:
                    write_component(zip_file,'customdata',customdata)
                else:
                    new_header.zipinfo['customdata']=(0,0,0)
                    new_header.compression_time['customdata']=0

                header_ser=packb(new_header.__dict__)
                header_size=asizeof(header_ser)
                new_header.zipinfo['header']=(header_size,header_size,asizeof(new_header))
                header_ser=packb(new_header.__dict__)
                zip_file.writestr('HEADER',header_ser)

            new_record=self.create()
            if res:=new_record.load(new_file_path):
                self.records.discard(new_record)
                new_record=None
                os_remove(new_file_path)
                messages.append(str(res))
            else:
                if group:
                    self.assign_new_group(new_record,group)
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
                if getattr(ex_de,'errno',None)!=2:
                    self.log.warning(f'removing incomplete repack failed: {ex_de}')
        finally:
            if not filesystem_was_loaded and getattr(record,'decompressed_filestructure',False):
                try:
                    record.unload_filestructure()
                    for component_name in record_data_fields:
                        if hasattr(record,component_name):
                            delattr(record,component_name)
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
        self.records_to_show=[]
        self_records_to_show_append=self.records_to_show.append

        info_curr_quant = 0
        info_curr_size = 0

        self_create=self.create
        for file_name,size in sorted(self.record_files_list):
            if self.abort_action:
                break

            self.log.info('db:%s',file_name)
            self.info_line = f'loading {file_name}'

            info_curr_quant+=1
            info_curr_size+=size
            new_record = self_create()

            if res:=new_record.load(sep.join([self.db_dir,file_name])) :
                self.log.warning(f'removing (3): {file_name=}')
                self.records.remove(new_record)
                load_errors.append(res)
            else:
                self_records_to_show_append( (new_record,info_curr_quant,info_curr_size,file_name) )
        self.update_sorted()

    def find_results_clean(self):
        for record in self.records:
            record.find_results_clean()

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


        del record
        self.update_sorted()
        return file_path
