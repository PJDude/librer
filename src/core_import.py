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

"""Import workflows for external record and catalog formats."""

from core_base import *

def _ignore_record_save_message(*_args,**_kwargs):
    return None


class LibrerCoreImportMixin:
    def import_records_wii_scan(self,import_filenames,res_list):
        self.log.info(f'import_records_wii:{",".join(import_filenames)}')

        #self.wii_import_core_info2 = 'init0'

        gc_disable()
        res = self.get_wii_files_dict(import_filenames)
        gc_collect()
        gc_enable()

        if len(res)==8:
            filenames_set,filenames_set_per_disk,wii_path_tuple_to_data,wii_path_tuple_to_data_per_disk,wii_paths_dict,wii_paths_dict_per_disk,cd_set,cd_set_per_disk = res

            quant_disks = len(wii_path_tuple_to_data_per_disk)

            quant_files,quant_folders = 0,0
            for k,v in wii_path_tuple_to_data.items():
                size,is_dir,is_file,is_symlink,is_bind,has_files,mtime,cd = v
                if is_dir:
                    quant_folders+=1
                elif is_file:
                    quant_files+=1

            #return quant_disks,quant_files,quant_folders,filenames_set,filenames_set_per_disk,wii_path_tuple_to_data,wii_path_tuple_to_data_per_disk,wii_paths_dict,wii_paths_dict_per_disk,cd_set,cd_set_per_disk
            res_list[0]= quant_disks,quant_files,quant_folders,filenames_set,filenames_set_per_disk,wii_path_tuple_to_data,wii_path_tuple_to_data_per_disk,wii_paths_dict,wii_paths_dict_per_disk,cd_set,cd_set_per_disk
        else:
            #return res
            res_list[0]= res

    def import_records_cathy_scan(self,import_filenames,res_list):
        self.log.info(f'import_records_cathy:{",".join(import_filenames)}')

        #self.cathy_import_core_info2 = 'init0'

        gc_disable()
        res = self.get_cathy_files_dict(import_filenames)
        gc_collect()
        gc_enable()

        if len(res)==8:
            filenames_set,filenames_set_per_disk,cathy_path_tuple_to_data,cathy_path_tuple_to_data_per_disk,cathy_paths_dict,cathy_paths_dict_per_disk,cd_set,cd_set_per_disk = res

            quant_disks = len(cathy_path_tuple_to_data_per_disk)

            quant_files,quant_folders = 0,0
            for k,v in cathy_path_tuple_to_data.items():
                size,is_dir,is_file,is_symlink,is_bind,has_files,mtime,cd = v
                if is_dir:
                    quant_folders+=1
                elif is_file:
                    quant_files+=1

            #return quant_disks,quant_files,quant_folders,filenames_set,filenames_set_per_disk,cathy_path_tuple_to_data,cathy_path_tuple_to_data_per_disk,cathy_paths_dict,cathy_paths_dict_per_disk,cd_set,cd_set_per_disk
            res_list[0]= quant_disks,quant_files,quant_folders,filenames_set,filenames_set_per_disk,cathy_path_tuple_to_data,cathy_path_tuple_to_data_per_disk,cathy_paths_dict,cathy_paths_dict_per_disk,cd_set,cd_set_per_disk
        else:
            #return res
            res_list[0]= res

    def import_records_vvv(self,compression_level,postfix,import_filename,volumename,volumeset,info,update_callback,group=None,progress_callback=None,cancel_check=None,print_func=None):
        import_res=[]
        new_record = self.create()

        expressions=''
        use_smin=False
        smin_int=0
        use_smax=False
        smax_int=0
        executable='Imported from VVV csv'
        parameters=''
        shell=False
        timeout=0
        crc=False

        new_record.header.scan_path = ''
        new_record.header.info = info

        def vvv_row(row):
            # parse_vvv_file() includes the volume name as first element.
            return row[1:] if len(row)==6 else row

        normalized_rows=[vvv_row(row) for row in volumeset]
        filenames=set()
        cd_set={row[4] for row in normalized_rows}
        new_record.customdata = tuple((0,0,cd_elem) for cd_elem in sorted(cd_set))
        customdata_helper={value:index for index,value in enumerate(new_record.customdata)}
        imported_entries=[]
        for path_elems,name,size,mtime,descr in normalized_rows:
            path=tuple(elem for elem in (*path_elems,name) if elem)
            filenames.update(path)
            cd_index=customdata_helper.get((0,0,descr)) if descr else None
            imported_entries.append((path,size,False,True,False,False,mtime,cd_index,bool(descr)))

        new_record.filenames = tuple(sorted(filenames))
        new_record.header.label = volumename

        new_record.filenames_helper = {fsname:fsname_index for fsname_index,fsname in enumerate(new_record.filenames)}

        self.build_imported_fs(new_record,imported_entries)

        new_file_path=path_join(
            self.db_dir,
            make_record_filename(volumename,'import-vvv',self.db_dir),
        )

        new_record.save(print_func or _ignore_record_save_message,file_path=new_file_path,compression_level=compression_level,progress_callback=progress_callback,cancel_check=cancel_check)

        self.records.remove(new_record)

        #############################################

        new_record_really = self.create()

        if res:=new_record_really.load(new_file_path) :
            self.records.remove(new_record_really)
            send2trash_delete(new_file_path)
            import_res.append(str(res))
        else:
            if group:
                self.assign_new_group(new_record_really,group)

            self._cache_record_header(new_record_really)
            update_callback(new_record_really)

        if import_res:
            return '\n'.join(import_res)

        return None

    def import_records_vvv_multi(self,compression_level,label,volume_rows,info,update_callback,group=None,progress_callback=None,cancel_check=None,print_func=None):
        """Build one record from VVV rows taken from several catalogs/volumes.

        ``volume_rows`` contains ``(volume_name, row)`` pairs where ``row`` is
        ``(path_elems, name, size, mtime, description)``. The volume name is
        used as the top level path component so entries from different volumes
        do not overwrite each other.
        """
        new_record = self.create()

        new_record.header.scan_path = ''
        new_record.header.info = info

        def vvv_row(row):
            # parse_vvv_file() includes the volume name as first element.
            return row[1:] if len(row)==6 else row

        normalized_rows=[(volume_name,vvv_row(row)) for volume_name,row in volume_rows]
        filenames=set()
        cd_set={row[4] for _volume_name,row in normalized_rows}
        new_record.customdata = tuple((0,0,cd_elem) for cd_elem in sorted(cd_set))
        customdata_helper={value:index for index,value in enumerate(new_record.customdata)}
        imported_entries=[]
        for volume_name,(path_elems,name,size,mtime,descr) in normalized_rows:
            path=tuple(elem for elem in (volume_name,*path_elems,name) if elem)
            filenames.update(path)
            cd_index=customdata_helper.get((0,0,descr)) if descr else None
            imported_entries.append((path,size,False,True,False,False,mtime,cd_index,bool(descr)))

        new_record.filenames = tuple(sorted(filenames))
        new_record.header.label = label
        new_record.filenames_helper = {fsname:fsname_index for fsname_index,fsname in enumerate(new_record.filenames)}

        self.build_imported_fs(new_record,imported_entries)

        new_file_path=path_join(
            self.db_dir,
            make_record_filename(label,'import-vvv',self.db_dir),
        )

        new_record.save(print_func or _ignore_record_save_message,file_path=new_file_path,compression_level=compression_level,progress_callback=progress_callback,cancel_check=cancel_check)

        self.records.remove(new_record)

        new_record_really = self.create()
        if res:=new_record_really.load(new_file_path) :
            self.records.remove(new_record_really)
            send2trash_delete(new_file_path)
            return str(res)
        if group:
            self.assign_new_group(new_record_really,group)
        self._cache_record_header(new_record_really)
        update_callback(new_record_really)
        return None

    def import_records_caf_do(self,compression_level,postfix,label, caf_names_dict,update_callback,filenames_set,caf_info,group=None,progress_callback=None,cancel_check=None,print_func=None):
        import_res=[]
        new_record = self.create()

        expressions=''
        use_smin=False
        smin_int=0
        use_smax=False
        smax_int=0
        executable='Imported from "Cathy" database'
        parameters=''
        shell=False
        timeout=0
        crc=False

        new_record.header.scan_path = ''
        new_record.header.info = caf_info

        new_record.filenames = tuple(sorted(list(filenames_set)))
        new_record.header.label = label

        new_record.filenames_helper = {fsname:fsname_index for fsname_index,fsname in enumerate(new_record.filenames)}
        self.build_imported_fs(new_record,self.caf_flat_entries(caf_names_dict))

        new_file_path=path_join(
            self.db_dir,
            make_record_filename(label,'import-cathy',self.db_dir),
        )

        new_record.save(print_func or _ignore_record_save_message,file_path=new_file_path,compression_level=compression_level,progress_callback=progress_callback,cancel_check=cancel_check)

        self.records.remove(new_record)

        #############################################

        new_record_really = self.create()

        if res:=new_record_really.load(new_file_path) :
            self.records.remove(new_record_really)
            send2trash_delete(new_file_path)
            import_res.append(str(res))
        else:
            if group:
                self.assign_new_group(new_record_really,group)

            self._cache_record_header(new_record_really)
            update_callback(new_record_really)

        if import_res:
            return '\n'.join(import_res)

        return None

    def import_records_caf_do_multi(self,compression_level,label,caf_names_dict_dict,update_callback,filenames_set,caf_info,group=None,progress_callback=None,cancel_check=None,print_func=None):
        import_res=[]
        new_record = self.create()

        expressions=''
        use_smin=False
        smin_int=0
        use_smax=False
        smax_int=0
        executable='Imported from "Cathy" database'
        parameters=''
        shell=False
        timeout=0
        crc=False

        new_record.header.scan_path = ''
        new_record.header.info = caf_info

        new_record.filenames = tuple(sorted(list(filenames_set)))
        new_record.header.label = label

        new_record.filenames_helper = {fsname:fsname_index for fsname_index,fsname in enumerate(new_record.filenames)}
        self.build_imported_fs(new_record,self.caf_flat_entries_multi(caf_names_dict_dict))

        new_file_path=path_join(
            self.db_dir,
            make_record_filename(label,'import-cathy',self.db_dir),
        )

        new_record.save(print_func or _ignore_record_save_message,file_path=new_file_path,compression_level=compression_level,progress_callback=progress_callback,cancel_check=cancel_check)

        self.records.remove(new_record)

        #############################################

        new_record_really = self.create()

        if res:=new_record_really.load(new_file_path) :
            self.records.remove(new_record_really)
            send2trash_delete(new_file_path)
            import_res.append(str(res))
        else:
            if group:
                self.assign_new_group(new_record_really,group)

            self._cache_record_header(new_record_really)
            update_callback(new_record_really)

        if import_res:
            return '\n'.join(import_res)

        return None

    def import_records_wii_do(self,compression_level,postfix,label,quant_files,quant_folders,filenames_set,wii_path_tuple_to_data,wii_paths_dict,cd_set,update_callback,group=None,progress_callback=None,cancel_check=None,print_func=None):
        import_res=[]

        new_record = self.create()

        expressions=''
        use_smin=False
        smin_int=0
        use_smax=False
        smax_int=0
        executable='Imported from "Where Is It?"'
        parameters=''
        shell=False
        timeout=0
        crc=False

        new_record.header.cde_list = [ [expressions,use_smin,smin_int,use_smax,smax_int,executable,parameters,shell,timeout,crc] ]
        new_record.header.cde_stats_size={}
        new_record.header.cde_stats_size[0]=0

        new_record.header.scan_path = 'Imported from "Where Is It?"'

        new_record.customdata = tuple((0,0,cd_elem) for cd_elem in cd_set)

        customdata_helper={value:index for index,value in enumerate(new_record.customdata)}

        new_record.filenames = tuple(sorted(list(filenames_set)))
        new_record.header.label = label

        new_record.filenames_helper = {fsname:fsname_index for fsname_index,fsname in enumerate(new_record.filenames)}

        new_record.header.quant_files = quant_files
        new_record.header.quant_folders = quant_folders

        imported_entries=[]
        paths=set(tuple(path) for path in wii_path_tuple_to_data)
        parent_paths={path[:depth] for path in paths for depth in range(1,len(path))}
        for path,data in wii_path_tuple_to_data.items():
            size,is_dir,is_file,is_symlink,is_bind,has_files,mtime,cd=data
            path=tuple(path)
            has_child=path in parent_paths
            if is_dir and not has_child and size>0:
                is_dir,is_file=False,True
            cd_index=customdata_helper.get((0,0,cd)) if cd else None
            imported_entries.append((path,size,is_dir,is_file,is_symlink,is_bind,mtime,cd_index,bool(cd)))
        self.build_imported_fs(new_record,imported_entries)

        new_file_path=path_join(
            self.db_dir,
            make_record_filename(label,'import-wii',self.db_dir),
        )

        new_record.save(print_func or _ignore_record_save_message,file_path=new_file_path,compression_level=compression_level,progress_callback=progress_callback,cancel_check=cancel_check)

        self.records.remove(new_record)

        #############################################
        new_record_really = self.create()

        if res:=new_record_really.load(new_file_path) :
            self.records.remove(new_record_really)
            send2trash_delete(new_file_path)
            import_res.append(str(res))
        else:
            if group:
                self.assign_new_group(new_record_really,group)

            self._cache_record_header(new_record_really)
            update_callback(new_record_really)

        if import_res:
            return '\n'.join(import_res)

        return None

    def import_records(
        self,import_filenames,update_callback,group,progress_callback=None,
        compression_level=9,cancel_check=None,
    ):
        self.log.info(f"import {','.join(import_filenames)}")

        import_res=[]
        import_index=0
        import_total=len(import_filenames)
        cache_updated=False

        def is_aborted():
            return bool(self.abort_action or (cancel_check and cancel_check()))

        for import_file in import_filenames:
            if is_aborted():
                break
            if progress_callback:
                progress_callback(import_index+1,import_total,basename(import_file),'Checking record format')
            new_file_path=None
            try:
                with ZipFile(import_file, "r") as src_zip_file:
                    header_data,header_info,header_component=read_record_header_parts(src_zip_file)
                    header=Header()
                    if isinstance(header_data,dict):
                        header.__dict__.update(header_data)
                    else:
                        header=header_data
                    legacy_format=False
                    if header_component=='header':
                        legacy_format=True

                    new_file_path=path_join(
                        self.db_dir,
                        make_record_filename(
                            header.label or basename(import_file),
                            'import',
                            self.db_dir,
                        ),
                    )
                    record_name=header.label or basename(import_file)

                    if header.data_format_version not in (*DATA_FORMAT_VERSION_CURRENT_LAYOUT,DATA_FORMAT_VERSION_OLD):
                        raise ValueError(f'unsupported record format: {header.data_format_version}')

                    current_format=bool(not legacy_format and header.data_format_version==DATA_FORMAT_VERSION)
                    if current_format:
                        if progress_callback:
                            progress_callback(import_index+1,import_total,record_name,'Copying current-format record')
                        if header.data_format_version==DATA_FORMAT_VERSION:
                            header.__dict__.update(header_info)
                        temp_new_header=deepcopy(header)
                        temp_new_header.data_format_version=DATA_FORMAT_VERSION
                        temp_new_header.history_stack.append((
                            IMPORT_CODE,
                            next_history_timestamp(temp_new_header.history_stack),
                            import_file,
                        ))

                        report_component_progress=(
                            (lambda stage: progress_callback(import_index+1,import_total,record_name,stage))
                            if progress_callback else None
                        )

                        with ZipFile(new_file_path, "w") as zip_file:
                            copy_current_record_components(
                                src_zip_file,
                                zip_file,
                                temp_new_header,
                                report_component_progress,
                                cancel_check=is_aborted,
                            )

                            write_record_headers(zip_file,temp_new_header)

                if not current_format:
                    # Legacy records are converted through LibrerRecord so the
                    # temporary import archive is written with the current fs_* fields.
                    legacy_record=self.create(update_sorted=False)
                    try:
                        if progress_callback:
                            progress_callback(import_index+1,import_total,record_name,'Loading record for conversion')
                        if load_error:=legacy_record.load(import_file,allow_legacy=True):
                            raise ValueError(load_error)
                        if progress_callback:
                            progress_callback(import_index+1,import_total,record_name,'Decompressing filesystem')
                        if not legacy_record.decompress_filestructure():
                            raise ValueError(f'cannot convert filesystem from {import_file}')
                        if legacy_record.header.items_cd:
                            if progress_callback:
                                progress_callback(import_index+1,import_total,record_name,'Decompressing custom data')
                            if not legacy_record.decompress_customdata():
                                raise ValueError(f'cannot convert custom data from {import_file}')

                        legacy_record.header.data_format_version=DATA_FORMAT_VERSION
                        legacy_record.header.history_stack.append((
                            IMPORT_CODE,
                            next_history_timestamp(legacy_record.header.history_stack),
                            import_file,
                        ))
                        if progress_callback:
                            progress_callback(import_index+1,import_total,record_name,'Compressing converted record')
                        report_component_progress=(
                            (lambda stage: progress_callback(import_index+1,import_total,record_name,stage))
                            if progress_callback else None
                        )
                        legacy_record.save(
                            _ignore_record_save_message,
                            file_path=new_file_path,
                            compression_level=compression_level,
                            progress_callback=report_component_progress,
                            cancel_check=is_aborted,
                        )
                    finally:
                        self.records.discard(legacy_record)

                if progress_callback:
                    progress_callback(import_index+1,import_total,record_name,'Adding record to repository')
                new_record = self.create(update_sorted=False)

                if res:=new_record.load(new_file_path) :
                    self.records.remove(new_record)
                    send2trash_delete(new_file_path)
                    import_res.append(str(res))
                else:
                    if group:
                        if group_error:=self.assign_new_group(new_record,group):
                            raise ValueError(group_error)

                    cache_updated=self._cache_record_header(new_record,persist=False) or cache_updated
                    update_callback(new_record)

            except CompressionCancelledError:
                self.log.info(f'import of {import_file} cancelled during compression')
                if new_file_path and path_exists(new_file_path):
                    try:
                        os_remove(new_file_path)
                    except OSError:
                        pass
                break
            except Exception as ex_in:
                message = f"import of '{import_file}' error : {ex_in}"
                self.log.error(message)
                import_res.append(message)

                if new_file_path:
                    try:
                        self.log.info(f'removing (1):{new_file_path=}')
                        send2trash_delete(new_file_path)
                    except Exception as ex_de:
                        cleanup_error=f"cannot remove failed imported record '{new_file_path}': {ex_de}"
                        self.log.error(cleanup_error)
                        import_res.append(cleanup_error)

            import_index+=1

        self.update_sorted()

        if cache_updated:
            self._write_record_header_cache()

        if repo_info_error:=self.write_repo_info():
            import_res.append(repo_info_error)

        if import_res:
            return '\n'.join(import_res)

        return None

    def run_import_subprocess(self,temp_dir,update_callback,config):
        """Run any record import using the versioned JSONL job protocol."""
        self.log.info('run_import_subprocess')
        self.import_error=None
        self.import_aborted=False
        self.import_done_received=False
        self.import_record_paths=[]
        self.import_record_count=0
        import_files=config.get('files') or []
        if isinstance(import_files,(str,bytes)):
            import_files=[import_files]
        self.import_records_expected=(
            len(import_files) if config.get('operation')=='records' else None
        )
        self.import_parse_file_index=0
        self.import_parse_file_count=0
        self.import_parse_file_name=''
        self.import_parse_current_bytes=0
        self.import_parse_total_bytes=0
        self.import_progress_current=0
        self.import_progress_total=0
        self.import_progress_file=''
        self.stdout_info_line_current=''
        self.stdout_compression_component=''
        self.stdout_compression_total_bytes=0
        self.stage=0

        try:
            with open(path_join(temp_dir,IMPORT_JSON_FILE),'w',encoding='utf-8') as file:
                file.write(json_dumps(config))
        except Exception as error:
            self.import_error=f'cannot write import config: {error}'
            return []

        command_line=[*self.record_exe,'import-job',temp_dir]
        self.abort_action=False
        self.abort_action_single=False

        self_log_info=self.log.info

        def append_error(message):
            message=str(message).strip()
            if message and message not in (self.import_error or '').split('\n'):
                self.import_error='\n'.join(filter(None,(self.import_error,message)))

        def handle_event(event):
            if not isinstance(event,dict) or event.get('protocol')!=1:
                raise ValueError(f'unsupported import event: {event!r}')
            if self.import_done_received:
                raise ValueError('record import subprocess emitted an event after completion')
            kind=event.get('type')
            if kind=='stage':
                stage=event.get('stage')
                if type(stage) is not int:
                    raise ValueError(f'invalid import stage event: {event!r}')
                if stage!=self.stage:
                    self.stdout_info_line_current=''
                self.stage=stage
            elif kind=='progress':
                stage_name=event.get('stage','import')
                if stage_name=='parsing':
                    self.stage=0
                elif stage_name=='compression':
                    self.stage=4
                else:
                    self.stage=1
                current=event.get('current',0)
                total=event.get('total',0)
                if isinstance(current,(int,float)) and isinstance(total,(int,float)):
                    self.import_progress_current=current
                    self.import_progress_total=total
                file_name=event.get('file','')
                if isinstance(file_name,str):
                    self.import_progress_file=file_name
                message=event.get('message','')
                if isinstance(message,str):
                    self.stdout_info_line_current=message
                if stage_name=='parsing':
                    file_index=event.get('file_index',0)
                    file_count=event.get('file_count',0)
                    if type(file_index) is int and type(file_count) is int:
                        self.import_parse_file_index=file_index
                        self.import_parse_file_count=file_count
                        self.import_parse_file_name=self.import_progress_file
                        self.import_parse_current_bytes=int(current)
                        self.import_parse_total_bytes=int(total)
                elif self.import_progress_file:
                    self.stdout_info_line_current=(
                        f'{self.import_progress_file}: {self.stdout_info_line_current}'
                        if self.stdout_info_line_current else self.import_progress_file
                    )
            elif kind=='compression':
                self.stage=4
                phase=event.get('phase')
                component=event.get('component','')
                if not isinstance(component,str):
                    raise ValueError(f'invalid compression event: {event!r}')
                self.stdout_compression_component=component
                current=event.get('current_bytes',0)
                total=event.get('total_bytes',self.stdout_compression_total_bytes)
                percent=event.get('percent',0)
                if phase=='serializing':
                    self.stdout_info_line_current=f'Serializing {component} ...'
                elif phase in ('start','progress'):
                    if phase=='start':
                        if not all(isinstance(value,(int,float)) for value in (current,total)):
                            raise ValueError(f'invalid compression start event: {event!r}')
                        percent=(current*100/total) if total else 0
                    if not all(isinstance(value,(int,float)) for value in (current,total,percent)):
                        raise ValueError(f'invalid compression progress event: {event!r}')
                    self.stdout_compression_total_bytes=int(total)
                    self.stdout_info_line_current=(
                        f'Compressing {component}\n'
                        f'{bytes_to_str(int(current))} / {bytes_to_str(int(total))} ({float(percent):.2f}%)'
                    )
                else:
                    raise ValueError(f'unknown compression phase: {phase!r}')
            elif kind=='record':
                path=event.get('path')
                if not isinstance(path,str) or not path:
                    raise ValueError(f'invalid imported record event: {event!r}')
                path=abspath(path)
                if path not in self.import_record_paths:
                    self.import_record_paths.append(path)
                    self.import_record_count+=1
            elif kind=='records-total':
                total=event.get('total')
                if type(total) is not int or total<0:
                    raise ValueError(f'invalid import record total event: {event!r}')
                self.import_records_expected=total
            elif kind=='error':
                message=event.get('message')
                if not isinstance(message,str) or not message:
                    raise ValueError(f'invalid import error event: {event!r}')
                append_error(message)
            elif kind=='done':
                paths=event.get('paths')
                if (
                    not isinstance(paths,list)
                    or not all(isinstance(path,str) and path for path in paths)
                    or not isinstance(event.get('success'),bool)
                    or not isinstance(event.get('aborted'),bool)
                ):
                    raise ValueError(f'invalid import completion event: {event!r}')
                self.import_record_paths=list(dict.fromkeys(abspath(path) for path in paths))
                self.import_record_count=len(self.import_record_paths)
                self.import_aborted=event['aborted']
                self.import_done_received=True
                if not event['success'] and not self.import_error and not self.import_aborted:
                    append_error('record subprocess reported import failure')
            else:
                raise ValueError(f'unknown import event type: {kind!r}')

        def threaded_run(info_semi_list,processes_semi_list):
            try:
                subprocess=uni_popen(command_line)
            except Exception as error:
                info_semi_list[0]=f'import subprocess error: {error}'
                return

            processes_semi_list[0]=subprocess
            read_line=subprocess.stdout.readline
            while True:
                line=read_line()
                if not line:
                    if subprocess.poll() is not None:
                        break
                    sleep(0.001)
                    continue
                line_strip=line.strip()
                if not line_strip or line_strip[0]=='#':
                    continue
                self_log_info(f'import:{line_strip}')
                try:
                    handle_event(json_loads(line_strip))
                except Exception as error:
                    append_error(f'invalid import subprocess output: {error}')
                    self_log_info(f'import line parse error: {error}; line: {line_strip}')
            subprocess.stdout.close()
            subprocess.wait()

        info_semi_list=[None]
        processes_semi_list=[None]
        job=Thread(target=lambda:threaded_run(info_semi_list,processes_semi_list),daemon=True)
        job.start()
        abort_started_at=None
        abort_forced=False

        while job.is_alive():
            subprocess=processes_semi_list[0]
            if subprocess and self.abort_action:
                send_signal(subprocess,temp_dir,0)
                abort_started_at=perf_counter()
                self.abort_action=False
            if (
                subprocess
                and abort_started_at is not None
                and perf_counter()-abort_started_at>=5
                and subprocess.poll() is None
            ):
                self_log_info('import abort did not finish in time; stopping record subprocess')
                kill_subprocess(subprocess,lambda message,force=None:self_log_info(message))
                abort_forced=True
                abort_started_at=None
            sleep(0.1)

        job.join()

        if info_semi_list[0]:
            append_error(info_semi_list[0])
            self_log_info(info_semi_list[0])
        subprocess=processes_semi_list[0]
        if subprocess:
            return_code=subprocess.returncode
            if return_code and not self.import_error:
                append_error(f'record subprocess exited with code {return_code}')
        elif not self.import_error:
            append_error('record import subprocess did not start')
        if abort_forced:
            self.import_aborted=True
            append_error('record import subprocess did not stop after abort was requested')
        elif subprocess and not self.import_done_received and not self.import_aborted:
            append_error('record import subprocess exited without a completion event')

        self.read_records_pre()

        imported_records=[]
        for record_path in self.import_record_paths:
            if not path_exists(record_path):
                append_error(f'imported record was not created: {record_path}')
                continue
            record=self.create(update_sorted=False)
            if res:=record.load(record_path):
                self.records.discard(record)
                try:
                    os_remove(record_path)
                except OSError:
                    pass
                append_error(res)
                continue
            self._cache_record_header(record)
            imported_records.append(record)
            update_callback(record)

        self.update_sorted()
        self.stage=5
        return imported_records

    def import_foreign_subprocess(
        self,temp_dir,update_callback,command,files,separate,label,
        compression_level,output_dir=None,
    ):
        config={
            'operation':'foreign',
            'command':command,
            'files':list(files),
            'separate':bool(separate),
            'label':label or '',
            'compression':compression_level,
            'output_dir':output_dir or self.db_dir,
        }
        return self.run_import_subprocess(temp_dir,update_callback,config)
