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


class PackCancelledError(RuntimeError):
    """Raised when record packing is cooperatively cancelled."""


class RecordComponentsDirectoryWriter:
    """ZipFile-like writer storing raw component payloads as plain files.

    It accepts the same ``writestr(name, data)`` calls as ZipFile, so the raw
    diagnostic archive layout can be reused for a directory dump without
    duplicating the serialization code.
    """

    def __init__(self,directory):
        self.directory=directory

    def writestr(self,name,data):
        if isinstance(data,str):
            data=data.encode('utf-8')
        with open(path_join(self.directory,name),'wb') as component_file:
            component_file.write(data)


class LibrerRecord:
    def __init__(self,label=None,scan_path=None):
        self.header = Header(label,scan_path)

        self.decompressed_filestructure = False
        self.decompressed_customdata = False
        self._occupancy_stats = None
        self._filesystem_storage_stats = None
        self._record_storage_stats = None
        self._record_component_names = {}
        self._customdata_extracted_size = None
        self._header_info_loaded = True
        self._header_history_loaded = True
        self._header_info_data = None
        self._loaded_header_from_cache = False
        self._header_cache_rejection = None

        self.filestructure = ()
        self.customdata = ()
        self.filenames = ()
        self.cd_indexes = {}

        self.search_results = []

        self.abort_action = False

        self.file_name = ''
        self.file_path = ''

    def search_results_clean(self):
        self.search_results = []

    def abort(self):
        self.abort_action = True

    def index_to_path_tuple(self,data_index):
        res=[]
        res_append = res.append

        self_fs_parents = self.fs_parents
        self_fs_names = self.fs_names

        while True:
            parent=self_fs_parents[data_index]
            if parent==-1:
                break

            res_append(self_fs_names[data_index])

            data_index=parent

        return tuple(res[::-1])

    def load(self,file_path,allow_legacy=False,header_cache=None):
        self.file_path = file_path
        self.file_name = basename(normpath(file_path))
        self.decompressed_filestructure = False
        self.decompressed_customdata = False
        self._occupancy_stats = None
        self._filesystem_storage_stats = None
        self._record_storage_stats = None
        self._header_info_loaded = False
        self._header_history_loaded = False
        self._header_info_data = None
        self._record_header_parts = None
        self._loaded_header_from_cache = False
        self._header_cache_rejection = None
        self._customdata_extracted_size = None

        if isinstance(header_cache,dict):
            try:
                cached_header=header_cache['header']
                cached_version=header_cache['version']
                cached_mtime_ns=header_cache['mtime_ns']
                cached_header_data=dict(cached_header) if isinstance(cached_header,dict) else None
                cached_record_size=header_cache['record_size']
                cached_ctime_ns=header_cache['ctime_ns']
                cached_file_id=header_cache['file_id']
                cached_cd_size=header_cache['cd_size']
                cached_cd_refs=header_cache['cd_refs']
                record_stat=stat(file_path)
                if (
                    not isinstance(cached_header,dict)
                    or 'header' in cached_header
                    or not isinstance(cached_header_data,dict)
                    or not isinstance(cached_version,str)
                    or type(cached_mtime_ns) is not int
                    or type(cached_record_size) is not int
                    or type(cached_ctime_ns) is not int
                    or type(cached_file_id) is not int
                    or type(cached_cd_size) is not int
                    or cached_cd_size < -1
                    or type(cached_cd_refs) is not int
                    or cached_cd_refs < -1
                    or record_header_cache_stat_data(record_stat)!={
                        'mtime_ns':cached_mtime_ns,
                        'ctime_ns':cached_ctime_ns,
                        'file_id':cached_file_id,
                        'record_size':cached_record_size,
                    }
                ):
                    raise ValueError('invalid cached record header')

                self.header=Header()
                self.header.__dict__.update(cached_header_data)
                self.header.data_format_version=cached_version
                self._header_info_loaded=False
                self._header_history_loaded=False
                self._header_info_data=None
                self._record_header_parts=(dict(cached_header_data),{})
                for field_name in obsolete_header_fields:
                    self.header.__dict__.pop(field_name,None)
                for field_name in occupancy_header_fields:
                    self.header.__dict__.pop(field_name,None)
                self.header.record_size=cached_record_size
                self.header.cd_size=cached_cd_size
                self.header.cd_refs=cached_cd_refs
                normalize_header_component_names(self.header)

                if self.header.data_format_version not in DATA_FORMAT_VERSION_CURRENT_LAYOUT:
                    raise ValueError('cached record format is unsupported')
                if self.header.data_format_version not in DATA_FORMAT_VERSION_DIRECT_READ and not allow_legacy:
                    raise ValueError('cached record requires legacy import')

                self.prepare_info()
                if record_header_cache_stat_data(stat(file_path))!={
                    'mtime_ns':cached_mtime_ns,
                    'ctime_ns':cached_ctime_ns,
                    'file_id':cached_file_id,
                    'record_size':cached_record_size,
                }:
                    raise ValueError('record changed while loading cached header')
                self._loaded_header_from_cache=True
                return False
            except Exception as cache_error:
                self._header_cache_rejection=str(cache_error)
                self._header_info_loaded=False

        try:
            with ZipFile(file_path, "r") as zip_file:
                header_dict,header_info,header_component=read_record_header_parts(zip_file)
                raw_header_data=(
                    dict(header_dict)
                    if isinstance(header_dict,dict)
                    else dict(getattr(header_dict,'__dict__',{}))
                )
                raw_header_data.pop('data_format_version',None)
                raw_header_info=dict(header_info) if isinstance(header_info,dict) else {}
                self._record_header_parts=(raw_header_data,raw_header_info)
                self.header = Header()
                if isinstance(header_dict,dict):
                    self.header.__dict__.update(header_dict)
                else:
                    self.header=header_dict
                stored_header_data=(
                    header_dict
                    if isinstance(header_dict,dict)
                    else getattr(header_dict,'__dict__',{})
                )
                for field_name in obsolete_header_fields:
                    self.header.__dict__.pop(field_name,None)
                for field_name in occupancy_header_fields:
                    self.header.__dict__.pop(field_name,None)
                for field_name in ('cde_stats_size','cde_stats_refs'):
                    if field_name not in stored_header_data:
                        values=header_info.get(field_name) if isinstance(header_info,dict) else None
                        if isinstance(values,dict):
                            setattr(self.header,field_name,values)
                self.header.record_size=stat(file_path).st_size
                normalize_header_component_names(self.header)

                if self.header.data_format_version in DATA_FORMAT_VERSION_CURRENT_LAYOUT and self.header.data_format_version not in DATA_FORMAT_VERSION_DIRECT_READ and not allow_legacy:
                    return f'record format {self.header.data_format_version} must be imported before loading from repository: {file_path}'
                if self.header.data_format_version not in DATA_FORMAT_VERSION_CURRENT_LAYOUT:
                    if not allow_legacy:
                        return f'loading "{file_path}" error: incompatible data format version: {self.header.data_format_version} vs {DATA_FORMAT_VERSION}'
                    if self.header.data_format_version != DATA_FORMAT_VERSION_OLD:
                        return f'loading "{file_path}" error: incompatible data format version (old): {self.header.data_format_version} vs {DATA_FORMAT_VERSION_OLD}'
                self._header_info_loaded=(
                    header_component=='header'
                    or self.header.data_format_version!=DATA_FORMAT_VERSION
                )
                self._header_history_loaded=self._header_info_loaded
                self._header_info_data=header_info

            try:
                self.prepare_info()
            except Exception as e_pi:
                #print(f'{e_pi=}')
                return (f'{e_pi=}')

        except Exception as e:
            return f'loading "{file_path}" error: "{e}"'

        return False

    def load_header_info(self):
        if self._header_info_loaded and self._header_history_loaded:
            return True
        try:
            header_info=self._header_info_data
            if header_info is None:
                with ZipFile(self.file_path,"r") as zip_file:
                    header_data,header_info,_component_name=read_record_header_parts(zip_file)
                if isinstance(header_data,dict):
                    self.header.__dict__.update(header_data)
                elif hasattr(header_data,'__dict__'):
                    self.header.__dict__.update(header_data.__dict__)
                normalize_header_component_names(self.header)
            if self._header_info_loaded:
                if 'history_stack' in header_info:
                    self.header.history_stack=header_info['history_stack']
                self._header_history_loaded=True
                return True
            self.header.__dict__.update(header_info)
            for field_name in obsolete_header_fields:
                self.header.__dict__.pop(field_name,None)
            normalize_header_component_names(self.header)
            self._header_info_loaded=True
            self._header_history_loaded=True
            return True
        except Exception as exc:
            print(f'file:{self.file_path}, ERROR loading record info header:{exc}')
            return False

    def save(self,print_func,file_path=None,compression_level=9,progress_callback=None,cancel_check=None):
        self_header = self.header
        if not self.load_header_info():
            raise ValueError(f'cannot load detailed header information from {self.file_path}')

        if file_path:
            self.file_name = basename(normpath(file_path))
        else:
            self.file_name = make_record_filename(
                self.header.label,
                'record',
                self.db_dir,
            )
            file_path = sep.join([self.db_dir,self.file_name])

        self.file_path = file_path

        self_header.compression_level = compression_level
        self_header.data_format_version = DATA_FORMAT_VERSION
        print_func(('stage',4),True)
        compression_stage_component=None
        compression_stage_initialized=False
        compression_component_offsets={}
        compression_total_input=0
        serialized_components={}
        serialization_times={}
        record_compressor=make_zstd_compressor(
            compression_level,
            max_window_log=ZSTD_COMPRESSION_PROGRESS_WINDOW_LOG,
        )

        def compress_with_header_update_wrapp(zip_file_par,data,datalabel=None,write_raw=False):
            progress_report=(
                (lambda current_input,total_input,complete: report_compression(
                    datalabel,current_input,total_input,complete
                ))
                if datalabel else None
            )
            compress_with_header_update(
                self_header,data,compression_level,datalabel,zip_file_par,write_raw,
                progress_callback=progress_report,
                compressor=record_compressor,
                cancel_check=cancel_check,
                serialized_data=serialized_components.get(datalabel),
                serialization_time=serialization_times.get(datalabel,0),
            )

        def report_serialization(component_name):
            nonlocal compression_stage_component,compression_stage_initialized
            compression_stage_component=component_name
            compression_stage_initialized=False
            message=f'Serializing {component_name} ...'
            print_func(('compression','serializing',component_name))
            if progress_callback:
                progress_callback(message)

        def report_compression(component_name,current_input,total_input,complete):
            nonlocal compression_stage_component,compression_stage_initialized
            current_total=compression_component_offsets[component_name]+current_input
            percent=round(
                (current_total*100/compression_total_input)
                if compression_total_input else (100 if complete else 0),
                2,
            )
            message=(
                f'Compressing {component_name}\n'
                f'{bytes_to_str(current_total)} / {bytes_to_str(compression_total_input)} ({percent:.2f}%)'
            )
            if compression_stage_component!=component_name:
                compression_stage_component=component_name
                compression_stage_initialized=False
            if not compression_stage_initialized:
                print_func((
                    'compression','start',component_name,
                    compression_total_input,compression_component_offsets[component_name],
                ),True)
                compression_stage_initialized=True
            else:
                print_func(('compression','progress',component_name,current_total,percent))
            if progress_callback:
                progress_callback(message)

        filesystem_data=filesystem_data_without_root({
            component_name:getattr(self,attribute_name)
            for component_name,attribute_name in record_data_components
        })
        compression_components=[
            (component_name,filesystem_data[component_name])
            for component_name,_attribute_name in record_filesystem_components
        ]
        if self.customdata:
            compression_components.append(('cd_indexes',filesystem_data['cd_indexes']))
            compression_components.append(('cd',self.customdata))

        for component_name,component_data in compression_components:
            if cancel_check and cancel_check():
                raise CompressionCancelledError('record compression was cancelled')
            report_serialization(component_name)
            serialization_start=perf_counter()
            serialized_component=packb(component_data)
            serialization_times[component_name]=perf_counter()-serialization_start
            serialized_components[component_name]=serialized_component
            compression_component_offsets[component_name]=compression_total_input
            compression_total_input+=len(serialized_component)

        #filenames=tuple(sorted(set(self.fs_names)))

        #filenames_dict_temp={}
        #for index,name in enumerate(filenames):
        #    filenames_dict_temp[name] = index

        #self.fs_names_indexes=[filenames_dict_temp[name] for name in self.fs_names]
        #del filenames_dict_temp

        try:
            with ZipFile(file_path,"w") as zip_file:
                for component_name,_attribute_name in record_filesystem_components:
                    compress_with_header_update_wrapp(zip_file,filesystem_data[component_name],component_name)

                if self.customdata:
                    compress_with_header_update_wrapp(zip_file,filesystem_data['cd_indexes'],'cd_indexes')
                else:
                    self_header.compression_time.pop('cd_indexes',None)

                #compress_with_header_update_wrapp(zip_file,self.fs_names_indexes,'fs_names_indexes')
                #compress_with_header_update_wrapp(zip_file,filenames,'filenames')

                if self.customdata:
                    compress_with_header_update_wrapp(zip_file,self.customdata,'cd')
                else:
                    self_header.compression_time['cd']=0

                write_record_headers(zip_file,self_header)
        except Exception:
            try:
                os_remove(file_path)
            except OSError:
                pass
            raise
        ############################################

        #self.filenames,self.filestructure = self.filestructure_new2old_data()

        #########

        self.prepare_info()

        print_func(('save','finished'),True)

    def save_debug_components(self,directory):
        """Write record components into directory for debugging.

        The directory receives the components exactly as stored in the original
        record archive plus their readable raw counterparts: a ``.msgpack`` and
        a ``.txt`` file per component, and the JSON header. The same helpers are
        used as for the former diagnostic raw archive.
        """
        if not self.load_header_info():
            raise ValueError(f'cannot load detailed header information from {self.file_path}')

        if not self.decompressed_filestructure and not self.decompress_filestructure():
            raise ValueError(f'cannot load filesystem from {self.file_path}')

        if self.header.items_cd and not self.decompressed_customdata:
            self.decompress_customdata()

        pathlib_Path(directory).mkdir(parents=True,exist_ok=True)

        # Stored components never contain the artificial root entry.
        filesystem_data=filesystem_data_without_root({
            component_name:getattr(self,attribute_name)
            for component_name,attribute_name in record_data_components
        })

        # Writing headers normalizes component names, so dump a copy of the
        # header to keep the loaded record untouched.
        diagnostic_header=deepcopy(self.header)
        writer=RecordComponentsDirectoryWriter(directory)

        # Copy the component files verbatim from the original record archive.
        with ZipFile(self.file_path,"r") as source_zip:
            for entry_name in source_zip.namelist():
                if not entry_name.endswith('/'):
                    writer.writestr(entry_name,source_zip.read(entry_name))

        def write_component(component_name,data):
            compress_with_header_update(
                diagnostic_header,data,diagnostic_header.compression_level,
                component_name,writer,True,
            )
            writer.writestr(
                f'{component_name}.json',
                json_dumps(data,ensure_ascii=False,indent=2,sort_keys=True),
            )

        for component_name,_attribute_name in record_filesystem_components:
            write_component(component_name,filesystem_data[component_name])

        if self.customdata:
            write_component('cd_indexes',filesystem_data['cd_indexes'])
            write_component('cd',self.customdata)

        write_record_headers(writer,diagnostic_header,diagnostic_json=True)

    def scan(self,print_func,abort_list,cde_list,check_dev=True,include_hidden=False,exclude_str=None):
        sum_size = 0
        quant_files = 0
        quant_folders = 0

        record_header=self.header
        record_header.files_cde_size_sum=0

        # Reserve index zero for the record root. Every scanned entry is added
        # directly to the indexed representation; no recursive scan_data tree
        # is constructed.
        self.fs_names=['']
        self.fs_codes=[LUT_encode[(True,False,False,False,False,True,False,False,False,False)]]
        self.fs_sizes=[0]
        self.fs_times=[0]
        self.cd_indexes={}
        self.fs_parents=[-1]
        self.scan_cd_info={}
        self._scan_packed=False
        fs_names=self.fs_names
        fs_codes=self.fs_codes
        fs_sizes=self.fs_sizes
        fs_times=self.fs_times
        fs_parents=self.fs_parents
        fs_names_append=fs_names.append
        fs_codes_append=fs_codes.append
        fs_sizes_append=fs_sizes.append
        fs_times_append=fs_times.append
        fs_parents_append=fs_parents.append

        #########################
        time_start = perf_counter()
        filenames_set=set()
        filenames_set_add = filenames_set.add

        if windows:
            exclude_str=(exclude_str or '').upper()

        exclude=tuple(exclude_str.split(';' if windows else ':')) if exclude_str else None

        path_join_loc=path_join
        scandir_loc=scandir
        stat_loc=stat
        is_hidden_loc=is_hidden
        fnmatch_loc=fnmatch
        abspath_loc=abspath
        normpath_loc=normpath
        sep_join=sep.join
        LUT_encode_loc = LUT_encode
        cde_list_loc = cde_list
        customdata_pool={}
        self.customdata_pool=customdata_pool
        customdata_pool_index=0
        self.cd_stat=[0]*len(cde_list_loc)
        cd_stat=self.cd_stat
        self_header_scan_path=record_header.scan_path
        files_cde_size_sum=0

        def collect_cde_candidate(scan_index,entry_name,parent_relpath,size,is_dir,is_symlink,is_bind):
            nonlocal customdata_pool_index, files_cde_size_sum
            if not cde_list_loc or is_dir or is_symlink or is_bind:
                return

            full_file_path=normpath_loc(abspath_loc(sep_join([self_header_scan_path,parent_relpath,entry_name]))).replace('/',sep)
            rule_nr=-1
            for expressions,use_smin,smin_int,use_smax,smax_int,executable,parameters,shell,timeout,crc in cde_list_loc:
                if any(abort_list):
                    break
                rule_nr+=1
                if use_smin and size<smin_int:
                    continue
                if use_smax and size>smax_int:
                    continue
                matched=False
                for expr in expressions:
                    if any(abort_list):
                        break
                    if fnmatch_loc(full_file_path,expr):
                        subpath=sep_join([parent_relpath,entry_name]) if parent_relpath else entry_name
                        customdata_pool[customdata_pool_index]=(scan_index,subpath,rule_nr,size)
                        customdata_pool_index+=1
                        cd_stat[rule_nr]+=1
                        files_cde_size_sum+=size
                        matched=True
                        break
                if matched:
                    break

        def scan_rec(path,parent_index,dev_call=None,parent_relpath=''):
            if any(abort_list) :
                return 0,0

            local_folder_size_with_subtree=0
            subitems=0

            nonlocal sum_size, quant_files, quant_folders

            try:
                with scandir_loc(path) as res:
                    local_folder_size = 0
                    local_folder_files_count = 0
                    local_folder_folders_count = 0

                    for entry in res:
                        if include_hidden or (not is_hidden_loc(entry)):
                            entry_name = entry.name

                            entry_name_to_check = entry_name.upper() if windows else entry_name
                            if (not bool(exclude) or all([not fnmatch_loc(entry_name_to_check,exclude_elem) for exclude_elem in exclude]) ):
                                subitems+=1
                                if any(abort_list) :
                                    break

                                filenames_set_add(entry_name)

                                is_dir,is_file,is_symlink = entry.is_dir(),entry.is_file(),entry.is_symlink()

                                scan_index=None
                                try:
                                    stat_res = stat_loc(entry)
                                    mtime = int(stat_res.st_mtime)
                                    dev=stat_res.st_dev
                                except Exception as e:
                                    print_func( ('error',f'stat {entry_name} error:{e}'),True )
                                    #size -1 <=> error, dev,in ==0
                                    is_bind = False
                                    size=-1
                                    mtime=0
                                    has_files = False
                                    code=LUT_encode_loc[(is_dir,is_file,is_symlink,is_bind,False,has_files,False,False,False,False)]
                                    scan_index=len(fs_names)
                                    fs_names_append(entry_name)
                                    fs_codes_append(code)
                                    fs_sizes_append(size)
                                    fs_times_append(mtime)
                                    fs_parents_append(parent_index)
                                else:
                                    is_bind=False
                                    if check_dev:
                                        if dev_call:
                                            if dev_call!=dev:
                                                #self.log.info('devices mismatch:%s %s %s %s' % (path,entry_name,dev_call,dev) )
                                                print_func( ('info',f'devices mismatch:{path},{entry_name},{dev_call},{dev}'),True )
                                                is_bind=True
                                        else:
                                            dev_call=dev

                                    if is_dir:
                                        if is_symlink :
                                            has_files = False
                                            size = 0
                                        elif is_bind:
                                            has_files = False
                                            size = 0
                                        else:
                                            # Reserve this node before scanning its children so
                                            # every child can store its parent index immediately.
                                            has_files=False
                                            code=LUT_encode_loc[(is_dir,is_file,is_symlink,is_bind,False,has_files,False,False,False,False)]
                                            scan_index=len(fs_names)
                                            fs_names_append(entry_name)
                                            fs_codes_append(code)
                                            fs_sizes_append(0)
                                            fs_times_append(mtime)
                                            fs_parents_append(parent_index)
                                            try:
                                                child_relpath=sep_join([parent_relpath,entry_name]) if parent_relpath else entry_name
                                                size,sub_sub_items = scan_rec(path_join_loc(path,entry_name),scan_index,dev_call,child_relpath)
                                            except Exception as sre:
                                                print_func( ('error',f'{path=},error:{sre=}'),True )
                                                size,sub_sub_items=0,0

                                            has_files = bool(sub_sub_items)
                                            local_folder_size_with_subtree += size

                                        local_folder_folders_count += 1
                                    else:
                                        if is_symlink :
                                            has_files = False
                                            size = 0
                                        else:
                                            has_files = False
                                            size = int(stat_res.st_size)
                                            local_folder_size += size

                                        local_folder_files_count += 1

                                    if scan_index is None:
                                        code=LUT_encode_loc[(is_dir,is_file,is_symlink,is_bind,False,has_files,False,False,False,False)]
                                        scan_index=len(fs_names)
                                        fs_names_append(entry_name)
                                        fs_codes_append(code)
                                        fs_sizes_append(size)
                                        fs_times_append(mtime)
                                        fs_parents_append(parent_index)
                                    else:
                                        code=LUT_encode_loc[(is_dir,is_file,is_symlink,is_bind,False,has_files,False,False,False,False)]
                                        fs_codes[scan_index]=code
                                        fs_sizes[scan_index]=size

                                collect_cde_candidate(scan_index,entry_name,parent_relpath,size,is_dir,is_symlink,is_bind)


                    sum_size += local_folder_size
                    quant_files += local_folder_files_count
                    quant_folders += local_folder_folders_count

                    print_func( ('scan',sum_size,quant_files,quant_folders,path) )

                return (local_folder_size_with_subtree+local_folder_size,subitems)

            except Exception as e:
                print_func( ('error', f'scandir {path} error:{e}'),True )

                return (local_folder_size_with_subtree,subitems)

        print_func( ('info',f'{exclude=}'),True )

        scan_rec(self.header.scan_path,0)
        self.customdata_pool_index=customdata_pool_index
        record_header.files_cde_size_sum=files_cde_size_sum

        record_header.scanned_size = sum_size
        record_header.quant_files = quant_files
        record_header.quant_folders = quant_folders

        time_end = perf_counter()

        try:
            record_header.free=disk_usage(record_header.scan_path).free
        except Exception as e:
            # Network, removable, or permission-restricted Windows paths may
            # be scannable even when free-space lookup is unavailable.
            print_func(('info',f'disk usage unavailable for {record_header.scan_path}: {e}'),True)
            record_header.free=-1

        record_header.scanning_time = time_end-time_start

        self.filenames = tuple(sorted(list(filenames_set)))

        self.header.cde_list = cde_list

        if cde_list:
            print_func( ('info','Preparing files pool for custom data extraction.'),True )
        else:
            # With no post-scan metadata to merge, finish the indexed record
            # now. record.py may call pack_data() again; it is idempotent.
            self.pack_data(print_func)

    # Legacy tree-based pool builder retained for callers using scan_like_data.
    # New record scans collect their CDE pool inline and do not call this helper.
    def prepare_customdata_pool_rec(self,print_func,abort_list,scan_like_data,parent_path):
        self_header = self.header
        scan_path = self_header.scan_path
        self_prepare_customdata_pool_rec = self.prepare_customdata_pool_rec

        cde_list = self_header.cde_list
        self_customdata_pool = self.customdata_pool
        sep_join=sep.join

        for entry_name,items_list in scan_like_data.items():
            size,is_dir,is_file,is_symlink,is_bind,has_files,mtime = items_list[0:7]

            if any(abort_list) :
                break
            try:
                subpath_list = parent_path + [entry_name]

                if not is_symlink and not is_bind:
                    if is_dir:
                        if has_files:
                            self_prepare_customdata_pool_rec(print_func,abort_list,items_list[7],subpath_list)
                    else:
                        subpath=sep_join(subpath_list)
                        ############################

                        full_file_path = normpath(abspath(sep_join([scan_path,subpath])))

                        matched = False

                        rule_nr=-1
                        for expressions,use_smin,smin_int,use_smax,smax_int,executable,parameters,shell,timeout,crc in cde_list:
                            if any(abort_list) :
                                break
                            if matched:
                                break

                            rule_nr+=1

                            if use_smin:
                                if size<smin_int:
                                    continue
                            if use_smax:
                                if size>smax_int:
                                    continue

                            for expr in expressions:
                                if any(abort_list) :
                                    break
                                if matched:
                                    break

                                if fnmatch(full_file_path,expr):
                                    self_customdata_pool[self.customdata_pool_index]=(items_list,subpath,rule_nr,size)
                                    self.customdata_pool_index += 1
                                    self.cd_stat[rule_nr]+=1
                                    self_header.files_cde_size_sum += size
                                    matched = True

            except Exception as e:
                #self.log.error('prepare_customdata_pool_rec error::%s',e )
                #print('prepare_customdata_pool_rec',e,entry_name,size,is_dir,is_file,is_symlink,is_bind,has_files,mtime)
                print_func( ('error','prepare_customdata_pool_rec:{e},{entry_name},{size},{is_dir},{is_file},{is_symlink},{is_bind},{has_files},{mtime}'),True )

    def extract_customdata(self,print_func,abort_list,max_subprocesses=0):
        self_header = self.header
        scan_path = self_header.scan_path
        scan_cd_info=self.scan_cd_info

        threads=max_subprocesses
        print_func( ('info',f'custom data extraction {max_subprocesses=}...'),True)

        self_header.files_cde_quant = 0
        self_header.files_cde_size = 0
        self_header.files_cde_errors_quant = defaultdict(int)
        self_header.cde_errors_quant_all = 0
        self_header.threads = threads

        files_cde_quant_sum = self_header.files_cde_quant_sum = len(self.customdata_pool)
        files_cde_size_sum = self_header.files_cde_size_sum
        cde_list = self.header.cde_list

        print_func( ('cdeinit',files_cde_quant_sum,files_cde_size_sum),True)

        if threads==0:
            threads = cpu_count()

        customdata_pool_per_thread = defaultdict(list)
        customdata_pool_per_thread_append=[
            customdata_pool_per_thread[thread_index].append
            for thread_index in range(threads)
        ]
        timeout_semi_list_per_thread = { thread_index:[None] for thread_index in range(threads) }
        self.killed = { thread_index:False for thread_index in range(threads) }

        thread_index = 0
        for val_tuple in self.customdata_pool.values():
            customdata_pool_per_thread_append[thread_index](val_tuple)
            thread_index+=1
            thread_index %= threads

        CD_OK_ID_loc = CD_OK_ID
        CD_DATA_ID_loc = CD_DATA_ID
        CD_ABORTED_ID_loc = CD_ABORTED_ID
        CD_EMPTY_ID_loc = CD_EMPTY_ID

        all_threads_data_list={}
        all_threads_files_cde_errors_quant = {}
        all_threads_customdata_stats_time = {}

        for thread_index in range(threads):
            all_threads_data_list[thread_index]=[0,0,0,0]
            all_threads_files_cde_errors_quant[thread_index]=defaultdict(int)
            all_threads_customdata_stats_time[thread_index]=defaultdict(float)

        time_start_all = perf_counter()

        single_thread = bool(threads==1)
        #############################################################
        def threaded_cde(timeout_semi_list,thread_index,thread_data_list,cde_errors_quant,cde_stats_time):

            aborted_string = 'Custom data extraction was aborted.'

            files_cde_quant = 0
            files_cde_size = 0
            cde_size_extracted = 0

            cde_errors_quant_all = 0

            perf_counter_loc = perf_counter
            self_killed = self.killed

            for (scan_index,subpath,rule_nr,size) in customdata_pool_per_thread[thread_index]:

                self_killed[thread_index]=False

                time_start = perf_counter_loc()
                if abort_list[0] : #wszystko
                    returncode=200
                    output = aborted_string
                    aborted = True
                    empty=True
                else:
                    expressions,use_smin,smin_int,use_smax,smax_int,executable,parameters,shell,timeout,do_crc = cde_list[rule_nr]
                    full_file_path = normpath(abspath(sep.join([scan_path,subpath]))).replace('/',sep)
                    command,command_info = get_command(executable,parameters,full_file_path,shell)

                    if single_thread:
                        print_func( ('cde',f'{full_file_path} ({bytes_to_str(size)})',size,cde_size_extracted,cde_errors_quant_all,files_cde_quant,files_cde_size) )

                    timeout_val=time()+timeout if timeout else None
                    #####################################

                    empty=False
                    try:
                        subprocess = uni_popen(command,shell)
                        timeout_semi_list[0]=(timeout_val,subprocess)
                    except Exception as re:
                        timeout_semi_list[0]=None
                        returncode=201
                        output = f'Exception: {re}'
                        aborted = False
                    else:
                        subprocess_stdout_readline = subprocess.stdout.readline
                        subprocess_poll = subprocess.poll

                        output_list = []
                        output_list_append = output_list.append

                        returncode=202
                        while True:
                            line = subprocess_stdout_readline()

                            output_list_append(line.rstrip())

                            if not line and subprocess_poll() is not None:
                                returncode=subprocess.returncode
                                timeout_semi_list[0] = None
                                break

                        subprocess.stdout.close()
                        subprocess.wait()

                        if self_killed[thread_index]:
                            output_list_append('Killed.')
                            aborted = True
                        else:
                            aborted = False

                        output = '\n'.join(output_list).strip()
                        if not output:
                            output = 'No output collected.'
                            returncode=203
                            empty=True

                    #####################################

                cde_stats_time[rule_nr]+=perf_counter_loc()-time_start

                if returncode or self_killed[thread_index] or aborted:
                    cde_errors_quant[rule_nr]+=1
                    cde_errors_quant_all+=1

                if not aborted:
                    files_cde_quant += 1
                    files_cde_size += size
                    cde_size_extracted += asizeof(output)

                thread_data_list[0:4]=[cde_size_extracted,cde_errors_quant_all,files_cde_quant,files_cde_size]

                new_elem={
                            CD_OK_ID_loc:bool(returncode==0 and not self_killed[thread_index] and not aborted),
                            CD_DATA_ID_loc:(rule_nr,returncode,output),
                            CD_ABORTED_ID_loc:aborted,
                            CD_EMPTY_ID_loc:empty
                        }

                scan_cd_info[scan_index]=new_elem

            sys.exit() #thread

        cde_threads = {}
        cde_thread_is_alive = {}
        any_thread_alive = True

        for thread_index_loop in range(threads):
            thread_index = thread_index_loop
            # Pass each worker's arguments directly. A lambda here captures the
            # loop variable by reference, so workers could all end up processing
            # the final thread's file bucket and counters.
            cde_threads[thread_index] = Thread(
                target=threaded_cde,
                args=(
                    timeout_semi_list_per_thread[thread_index],
                    thread_index,
                    all_threads_data_list[thread_index],
                    all_threads_files_cde_errors_quant[thread_index],
                    all_threads_customdata_stats_time[thread_index],
                ),
                daemon=True,
            )
            cde_threads[thread_index].start()

        self_killed = self.killed

        while any_thread_alive:
            any_thread_alive = False
            now = time()
            for thread_index in range(threads):
                if cde_threads[thread_index].is_alive():
                    any_thread_alive = True
                    if timeout_semi_list_per_thread[thread_index][0]:
                        timeout_val,subprocess = timeout_semi_list_per_thread[thread_index][0]
                        if any(abort_list) or (timeout_val and now>timeout_val):
                            kill_subprocess(subprocess,print_func)
                            self_killed[thread_index]=True
                            abort_list[1]=False

            cde_size_extracted=0
            cde_errors_quant_all=0
            files_cde_quant=0
            files_cde_size=0

            for thread_index in range(threads):
                thread_data_list = all_threads_data_list[thread_index]

                cde_size_extracted+=thread_data_list[0]
                cde_errors_quant_all+=thread_data_list[1]
                files_cde_quant+=thread_data_list[2]
                files_cde_size+=thread_data_list[3]

            if threads!=1:
                print_func( ('cde','(multithread run)',0,cde_size_extracted,cde_errors_quant_all,files_cde_quant,files_cde_size) )

            sleep(0.1)

        self_header.cde_errors_quant_all = cde_errors_quant_all

        self_header.files_cde_quant = files_cde_quant
        self_header.files_cde_size = files_cde_size
        self_header.cde_stats_time_all = perf_counter()-time_start_all

        print_func( ('info','Custom data extraction finished. Merging ...'),True)

        customdata_helper={}
        customdata=[]
        cd_index=0
        customdata_append = customdata.append

        files_cde_errors_quant = defaultdict(int)
        customdata_stats_size=defaultdict(int)
        customdata_stats_uniq=defaultdict(int)
        customdata_stats_refs=defaultdict(int)
        customdata_stats_time=defaultdict(float)

        CD_INDEX_ID_loc = CD_INDEX_ID
        for thread_index in range(threads):

            for rule_nr,val in all_threads_files_cde_errors_quant[thread_index].items():
                files_cde_errors_quant[rule_nr] += val

            for rule_nr,val in all_threads_customdata_stats_time[thread_index].items():
                customdata_stats_time[rule_nr] += val

            for (scan_index,subpath,rule_nr,size) in customdata_pool_per_thread[thread_index]:
                new_elem = scan_cd_info[scan_index]
                cd_field = new_elem[CD_DATA_ID_loc]

                try:
                    used_cd_index = customdata_helper[cd_field]
                    new_elem[CD_INDEX_ID_loc]=used_cd_index
                except:
                    customdata_helper[cd_field] = new_elem[CD_INDEX_ID_loc] = cd_index
                    cd_index+=1

                    customdata_append(record_data_to_tuples(cd_field))

                    customdata_stats_size[rule_nr]+=asizeof(cd_field)
                    customdata_stats_uniq[rule_nr]+=1

                customdata_stats_refs[rule_nr]+=1

        print_func( ('info','Custom data post-processing finished.'),True)

        for thread_index in range(threads):
            cde_threads[thread_index].join()

        del self.customdata_pool

        self_header.files_cde_errors_quant=files_cde_errors_quant
        self_header.cde_stats_size=customdata_stats_size
        self_header.cde_stats_uniq=customdata_stats_uniq
        self_header.cde_stats_refs=customdata_stats_refs
        self_header.cde_stats_time=customdata_stats_time
        self.customdata=tuple(customdata)

        print_func(('cde-done',cde_size_extracted,cde_errors_quant_all,files_cde_quant,files_cde_size),True)

    #############################################################
    def sld_recalc_rec(self,scan_like_data):
        new_size_on_this_level = 0
        new_files_quant_on_this_level = 0
        new_folders_quant_on_this_level = 0

        for entry_name,items_list in scan_like_data.items():
            (size,is_dir,is_file,is_symlink,is_bind,has_files,mtime) = items_list[0:7]

            elem_index = 7
            if has_files:
                sub_dict = items_list[elem_index]
                elem_index+=1

                sub_size,sub_quant,sub_folders_quant = self.sld_recalc_rec(sub_dict)
                new_size_on_this_level+=sub_size
                new_files_quant_on_this_level+=sub_quant
                new_folders_quant_on_this_level+=sub_folders_quant+1

                if size==0:
                    items_list[0]=sub_size
            elif is_file:
                new_files_quant_on_this_level+=1
                new_size_on_this_level+=size
            else:
                new_folders_quant_on_this_level+=1

        #scan_like_data[0]=new_size_on_this_level
        return new_size_on_this_level,new_files_quant_on_this_level,new_folders_quant_on_this_level

    #############################################################
    def tupelize_rec(self,scan_like_data,results_queue_put):
        LUT_encode_loc = LUT_encode

        self_tupelize_rec = self.tupelize_rec

        sub_list = []
        for entry_name,items_list in scan_like_data.items():
            try:
                entry_name_index = self.filenames_helper[entry_name]
            except Exception as VE:
                print('filenames error:',entry_name,VE)
            else:
                try:
                    (size,is_dir,is_file,is_symlink,is_bind,has_files,mtime) = items_list[0:7]

                    try:
                        elem_index = 7
                        if has_files:
                            sub_dict = items_list[elem_index]
                            elem_index+=1
                    except:
                        #print('f1 error')
                        sub_dict={}

                    try:
                        info_dict = items_list[elem_index]
                    except:
                        has_cd = False
                        cd_ok = False
                        cd_aborted = False
                        cd_empty = False
                    else:
                        #if 'cd_ok' in info_dict:
                        if CD_OK_ID in info_dict:
                            cd_ok = info_dict[CD_OK_ID]
                            cd_index = info_dict[CD_INDEX_ID]
                            has_cd = True
                        else:
                            cd_ok = False
                            has_cd = False

                        if CD_ABORTED_ID in info_dict:
                            cd_aborted = info_dict[CD_ABORTED_ID]
                        else:
                            cd_aborted = False

                        if CD_EMPTY_ID in info_dict:
                            cd_empty = info_dict[CD_EMPTY_ID]
                        else:
                            cd_empty = False

                    code_new = LUT_encode_loc[ (is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,cd_aborted,cd_empty,False) ]

                    sub_list_elem=[entry_name_index,code_new,size,mtime]

                    if has_files:
                        sub_list_elem.append(self_tupelize_rec(sub_dict,results_queue_put))

                    if has_cd: #only files
                        sub_list_elem.append( cd_index )

                    sub_list.append( tuple(sub_list_elem) )

                except Exception as e:
                    #self.log.error('tupelize_rec error:%s',e )
                    results_queue_put(f'tupelize_rec error:{e}' )
                    #print('tupelize_rec error:',e,' entry_name:',entry_name)

        return tuple(sorted(sub_list,key = lambda x : x[1:4]))
    #############################################################

    def pack_data(self,results_queue_put,batch_size=RECORD_PACK_BATCH_SIZE,cancel_check=None):
        if getattr(self,'_scan_packed',False):
            return

        batch_size=max(1,int(batch_size))
        is_cancelled=cancel_check or (lambda: self.abort_action)

        def check_cancelled():
            if is_cancelled():
                raise PackCancelledError('record packing was cancelled')

        def iter_batches(length):
            for start in range(0,length,batch_size):
                check_cancelled()
                yield range(start,min(start+batch_size,length))

        def report_progress(message):
            results_queue_put(('info',message))

        LUT_encode_loc=LUT_encode
        LUT_decode_loc=LUT_decode
        self_header=self.header
        fs_names=self.fs_names
        fs_codes=self.fs_codes
        fs_sizes=self.fs_sizes
        fs_times=self.fs_times
        fs_parents=self.fs_parents
        cd_indexes=self.cd_indexes
        cd_indexes_pop=cd_indexes.pop
        scan_cd_info=self.scan_cd_info
        scan_cd_info_get=scan_cd_info.get
        # Apply CDE results to their existing nodes, then sort sibling indices
        # with the same code/size/time key used by the former tuple converter.
        children_by_parent=defaultdict(list)
        report_progress('Building filesystem parent index ...')
        for batch in iter_batches(len(fs_parents)):
            for index in batch:
                parent_index=fs_parents[index]
                if parent_index>=0:
                    children_by_parent[parent_index].append(index)
        children_by_parent_get=children_by_parent.get

        if fs_names:
            root_bits=list(LUT_decode_loc[fs_codes[0]])
            root_bits[5]=bool(children_by_parent.get(0))
            fs_codes[0]=LUT_encode_loc[tuple(root_bits)]

        report_progress('Merging custom data indexes and filesystem flags ...')
        for batch in iter_batches(max(0,len(fs_names)-1)):
            for index in batch:
                index+=1
                try:
                    is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,cd_aborted,cd_empty,aux2=LUT_decode_loc[fs_codes[index]]
                    has_files=bool(children_by_parent_get(index))
                    info_dict=scan_cd_info_get(index)
                    if info_dict is None:
                        has_cd=cd_ok=cd_aborted=cd_empty=False
                        cd_index=None
                    else:
                        info_dict_get=info_dict.get
                        has_cd=CD_OK_ID in info_dict
                        cd_ok=bool(info_dict_get(CD_OK_ID,False))
                        cd_aborted=bool(info_dict_get(CD_ABORTED_ID,False))
                        cd_empty=bool(info_dict_get(CD_EMPTY_ID,False))
                        cd_index=info_dict_get(CD_INDEX_ID) if has_cd else None
                    if cd_index is None:
                        cd_indexes_pop(index,None)
                    else:
                        cd_indexes[index]=cd_index
                    fs_codes[index]=LUT_encode_loc[(is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,cd_aborted,cd_empty,aux2)]
                except Exception as e:
                    results_queue_put(f'pack_data error:{e}')

        report_progress('Sorting entries by code, size, and time ...')
        sort_key=lambda index:(fs_codes[index],fs_sizes[index],fs_times[index])
        for children in children_by_parent.values():
            check_cancelled()
            children.sort(key=sort_key)

        order=[0] if fs_names else []
        stack=[0] if fs_names else []
        order_extend=order.extend
        stack_pop=stack.pop
        stack_extend=stack.extend
        order_total=max(0,len(fs_names)-1)
        order_count_width=max(12,len(str(order_total)))
        order_last_report=perf_counter()
        order_progress=f'{len(order)-1:>{order_count_width}}/{order_total:>{order_count_width}}'
        report_progress(f'Ordering directory entries: {order_progress} ...')
        while stack:
            check_cancelled()
            parent_index=stack_pop()
            children=children_by_parent_get(parent_index,())
            order_extend(children)
            now=perf_counter()
            if now-order_last_report>=0.5:
                order_last_report=now
                order_progress=f'{len(order)-1:>{order_count_width}}/{order_total:>{order_count_width}}'
                report_progress(f'Ordering directory entries: {order_progress} ...')
            subfolders=[index for index in children if children_by_parent_get(index)]
            stack_extend(reversed(subfolders))
            now=perf_counter()
            if now-order_last_report>=0.5:
                order_last_report=now
                order_progress=f'{len(order)-1:>{order_count_width}}/{order_total:>{order_count_width}}'
                report_progress(f'Ordering directory entries: {order_progress} ...')

        if len(order)!=len(fs_names):
            results_queue_put(f'pack_data error:unreachable nodes {len(fs_names)-len(order)}')
            return

        report_progress('Reindexing filesystem names, codes, sizes, times, and parents ...')
        old_to_new={}
        for batch in iter_batches(len(order)):
            for new_index in batch:
                old_to_new[order[new_index]]=new_index
        packed_names=[]
        packed_codes=[]
        packed_sizes=[]
        packed_times=[]
        packed_parents=[]
        packed_names_append=packed_names.append
        packed_codes_append=packed_codes.append
        packed_sizes_append=packed_sizes.append
        packed_times_append=packed_times.append
        packed_parents_append=packed_parents.append
        for batch in iter_batches(len(order)):
            for new_index in batch:
                old_index=order[new_index]
                packed_names_append(fs_names[old_index])
                packed_codes_append(fs_codes[old_index])
                packed_sizes_append(fs_sizes[old_index])
                packed_times_append(fs_times[old_index])
                parent_index=fs_parents[old_index]
                packed_parents_append(-1 if parent_index<0 else old_to_new[parent_index])
        check_cancelled()
        self.fs_names=tuple(packed_names)
        self.fs_codes=tuple(packed_codes)
        self.fs_sizes=tuple(packed_sizes)
        self.fs_times=tuple(packed_times)
        packed_cd_indexes={}
        report_progress('Reindexing custom data references ...')
        for n,(old_index,cd_index) in enumerate(cd_indexes.items()):
            if n%batch_size==0:
                check_cancelled()
            packed_cd_indexes[old_to_new[old_index]]=cd_index
        self.cd_indexes=packed_cd_indexes
        self.fs_parents=tuple(packed_parents)

        # New records use the indexed fields; retain an empty legacy member for
        # the temporary archive written by save().
        self.filestructure=()
        self_header.items_names=len(self.filenames)
        self_header.items_cd=len(self.customdata)
        self._scan_packed=True
        self.scan_cd_info.clear()

    def remove_cd_rec(self,tuple_like_data):
        LUT_decode_loc = LUT_decode

        self_remove_cd_rec = self.remove_cd_rec

        is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,cd_aborted,cd_empty,aux2 = LUT_decode_loc[tuple_like_data[1]]

        has_cd=False
        cd_ok=False

        code = LUT_encode[ (is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,cd_aborted,cd_empty,aux2) ]

        new_list = [tuple_like_data[0],code,tuple_like_data[2],tuple_like_data[3]]

        elem_index=4
        if has_files:
            sub_new_list=[]
            for sub_structure in tuple_like_data[elem_index]:
                sub_new_list.append(self_remove_cd_rec(sub_structure))
            elem_index+=1
            new_list.append(tuple(sorted( sub_new_list,key = lambda x : x[1:4] )))

        for elem in tuple_like_data[elem_index:]:
            new_list.append(elem)

        return tuple(new_list)

    ########################################################################################

    def filestructure_old2new(self,filestructure,filenames):
        print('#filestructure_old2new:1')

        name_list,code_list,size_list,mtime_list,cd_nr_list,parent_list=[],[],[],[],[],[]

        name_list_append = name_list.append
        code_list_append = code_list.append
        size_list_append = size_list.append
        mtime_list_append = mtime_list.append
        parent_list_append = parent_list.append
        cd_nr_list_append = cd_nr_list.append

        LUT_decode_loc = LUT_decode
        #filenames_loc = filenames

        def dive(filestructure_level,parent_index):
            #print('dive loop:',parent_index)
            sub_data_list_to_call=[]
            sub_data_list_to_call_append = sub_data_list_to_call.append
            for data_entry in filestructure_level:
                name_nr,code,size,mtime = data_entry[0:4]

                try:
                    name = filenames[int(name_nr)]
                except:
                    #name = f"NONAME:{name_nr}"
                    name = ''

                name_list_append(name)
                code_list_append(code)
                size_list_append(size)
                mtime_list_append(mtime)
                parent_list_append(parent_index)

                is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,cd_aborted,cd_empty,aux2 = LUT_decode_loc[code]

                if has_files:
                    sub_data_list_to_call_append( (data_entry[4],len(parent_list)-1) )

                cd_nr_list_append(data_entry[4] if has_cd else None)

            for next_filestructure_level,next_parent_index in sub_data_list_to_call:
                dive(next_filestructure_level,next_parent_index)

        try:
            dive([filestructure],-1)
        except Exception as de:
            print("#ERROR - dive failed:",str(de))

        print('#filestructure_old2new:2')

        self.fs_names=tuple(name_list)
        self.fs_codes=tuple(code_list)
        self.fs_sizes=tuple(size_list)
        self.fs_times=tuple(mtime_list)
        self.fs_parents=tuple(parent_list)
        self.cd_indexes={index:cd_index for index,cd_index in enumerate(cd_nr_list) if cd_index is not None}

    ##########################
    def parents2children_conv(self):
        fs_children=defaultdict(list)
        fs_parents=self.fs_parents
        fs_codes=self.fs_codes
        lut_decode=LUT_decode
        lut_encode=LUT_encode
        fs_children_get=fs_children.get

        for index,parent_index in enumerate(fs_parents):
            fs_children[parent_index].append(index)

        # The table uses has_files to decide whether to expand a directory.
        # Rebuild that bit from the authoritative parent index so records with
        # stale flags still show their children when opened.
        fs_codes=list(fs_codes)
        for index,code in enumerate(fs_codes):
            code_bits=list(lut_decode[code])
            has_children=bool(fs_children_get(index))
            if code_bits[5]!=has_children:
                code_bits[5]=has_children
                fs_codes[index]=lut_encode[tuple(code_bits)]

        fs_children_by_index={}

        for index in range(len(fs_parents)):
            fs_children_by_index[index]=tuple(fs_children_get(index,()))
        self.fs_codes=tuple(fs_codes)
        self.fs_children=fs_children_by_index
        #print(f'{self.fs_children=}')

    ##########################
    def filestructure_new2old_data(self):
        children_of_parent=defaultdict(list)

        LUT_decode_loc = LUT_decode
        cd_indexes_get=self.cd_indexes.get
        fs_names=self.fs_names
        fs_codes=self.fs_codes
        fs_sizes=self.fs_sizes
        fs_times=self.fs_times
        fs_parents=self.fs_parents

        for index,(name,code,size,mtime,parent) in enumerate(zip(fs_names,fs_codes,fs_sizes,fs_times,fs_parents)):
            cd_nr=cd_indexes_get(index)
            children_of_parent[parent].append( (index,name,code,size,mtime,cd_nr) )

        new_filenames=list(sorted(set(fs_names)))
        new_filenames_index={name:index for index,name in enumerate(new_filenames)}

        def get_data_level(parent_index):
            res_dict={}
            res_dict_index=0

            for (index,name,code,size,mtime,cd_nr) in children_of_parent[parent_index]:
                is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,cd_aborted,cd_empty,aux2 = LUT_decode_loc[code]
                name_nr = new_filenames_index[name]
                data_entry = [name_nr,code,size,mtime]

                if has_files:
                    data_entry.append(get_data_level(index))

                if has_cd:
                    data_entry.append(cd_nr)
                res_dict[res_dict_index] = tuple(data_entry)
                res_dict_index+=1
            return tuple(res_dict.values())

        try:
            size,mtime = 0,0
            is_dir = True
            is_file = False
            is_symlink = False
            is_bind = False
            has_cd = False
            has_files = True
            cd_ok = False

            code = LUT_encode[ (is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,False,False,False) ]
            new_filestructure = (0,code,size,mtime,get_data_level(0))
        except Exception as de:
            new_filestructure=[]
            print("#get_data_level failed:",str(de))

        return new_filenames,new_filestructure

    ########################################################################################

    def search_items(self,
            print_func,
            size_min,size_max,
            timestamp_min,timestamp_max,
            name_search_kind,name_func_to_call,
            cd_search_kind,cd_func_to_call,
            type_folders,type_files,
            print_info_fn,
            progress_callback=None,
            cancel_check=None):

        self.decompress_filestructure()

        fs_names=self.fs_names
        fs_codes=self.fs_codes
        fs_sizes=self.fs_sizes
        fs_times=self.fs_times
        fs_parents=self.fs_parents
        cd_indexes_get=self.cd_indexes.get

        search_progress = 0
        total_items = len(fs_names)
        last_progress_report = perf_counter()
        search_aborted = False

        if cd_search_kind!='dont':
            self.decompress_customdata()

        LUT_decode_loc = LUT_decode
        perf_counter_loc = perf_counter

        use_size = bool(size_min or size_max)
        use_timestamp = bool(timestamp_min or timestamp_max)

        cd_search_kind_is_regexp_glob_or_fuzzy = bool(cd_search_kind in ('regexp','glob','fuzzy'))
        cd_search_kind_is_dont_or_without = bool(cd_search_kind in ('dont','without'))

        when_folder_may_apply = bool(cd_search_kind_is_dont_or_without and not use_size and not use_timestamp and type_folders)
        cd_search_kind_is_any = bool(cd_search_kind=='any')
        cd_search_kind_is_without = bool(cd_search_kind=='without')
        cd_search_kind_is_error = bool(cd_search_kind=='error')
        cd_search_kind_is_empty = bool(cd_search_kind=='empty')
        cd_search_kind_is_aborted = bool(cd_search_kind=='aborted')

        name_search_kind_is_error = bool(name_search_kind=='error')

        self_customdata = self.customdata

        name_func_to_call_bool = bool(name_func_to_call)
        cd_func_to_call_bool = bool(cd_func_to_call)

        size_min_bool = bool(size_min)
        size_max_bool = bool(size_max)
        timestamp_min_bool = bool(timestamp_min)
        timestamp_max_bool = bool(timestamp_max)

        name_func_to_call_res_cache = {}
        cd_func_to_call_res_cache = {}

        self_index_to_path_tuple = self.index_to_path_tuple
        for index,(name,code,size,mtime,parent) in enumerate(zip(fs_names,fs_codes,fs_sizes,fs_times,fs_parents)):
            if cancel_check and cancel_check():
                search_aborted = True
                break

            cd_nr=cd_indexes_get(index)
            search_progress +=1
            if progress_callback:
                now=perf_counter_loc()
                if search_progress%512==0 or now-last_progress_report>=0.2:
                    progress_callback(search_progress,total_items)
                    last_progress_report=now

            is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,cd_aborted,cd_empty,aux2 = LUT_decode_loc[code]

            if name_search_kind_is_error:
                if size>-1:
                    continue

            if is_dir :
                if when_folder_may_apply:
                    #katalog moze spelniac kryteria naazwy pliku ale nie ma rozmiaru i custom data
                    if name_func_to_call_bool:
                        try:
                            name_func_to_call_res = name_func_to_call_res_cache[name]
                        except:
                            try:
                                name_func_to_call_res = name_func_to_call_res_cache[name] = name_func_to_call(name)
                            except Exception as e:
                                print_info_fn(f'search_items(1a):{e}' )
                                continue

                        if name_func_to_call_res:
                            print_func( (search_progress,index,size,mtime,self_index_to_path_tuple(index) ) )

            elif is_file:
                if not type_files:
                    continue

                if use_size:
                    if size<0:
                        continue

                    if size_min_bool:
                        if size<size_min:
                            continue
                    if size_max_bool:
                        if size>size_max:
                            continue
                if use_timestamp:
                    if timestamp_min_bool:
                        if mtime<timestamp_min:
                            continue
                    if timestamp_max_bool:
                        if mtime>timestamp_max:
                            continue

                if name_func_to_call:
                    try:
                        name_func_to_call_res = name_func_to_call_res_cache[name]
                    except:
                        try:
                            name_func_to_call_res = name_func_to_call_res_cache[name] = name_func_to_call(name)
                        except Exception as e:
                            print_info_fn(f'search_items(1b):{e}' )
                            continue

                    if not name_func_to_call_res:
                        continue

                #oczywistosc
                #if cd_search_kind=='dont':
                #    pass

                if cd_search_kind_is_any:
                    if not has_cd or not cd_ok:
                        continue
                elif cd_search_kind_is_regexp_glob_or_fuzzy:
                    if has_cd and cd_ok:
                        cd_data = self_customdata[cd_nr][2]
                    else:
                        continue

                    if cd_func_to_call_bool:
                        try:
                            cd_func_to_call_res = cd_func_to_call_res_cache[cd_nr]
                        except:
                            try:
                                cd_func_to_call_res = cd_func_to_call_res_cache[cd_nr] = cd_func_to_call(cd_data)
                            except Exception as e:
                                print_info_fn(f'search_items(2):{e}' )
                                continue

                        if not cd_func_to_call_res:
                            continue

                    else:
                        continue
                elif cd_search_kind_is_without:
                    if has_cd:
                        continue
                elif cd_search_kind_is_error:
                    if has_cd:
                        if cd_ok:
                            continue
                    else:
                        continue
                elif cd_search_kind_is_empty:
                    if has_cd:
                        if not cd_empty:
                            continue
                    else:
                        continue
                elif cd_search_kind_is_aborted:
                    if has_cd:
                        if not cd_aborted:
                            continue
                    else:
                        continue

                print_func( (search_progress,index,size,mtime,self_index_to_path_tuple(index) ) )

        if progress_callback:
            progress_callback(search_progress,total_items)
        print_func( (search_progress,) )
        return search_aborted

    def search_items_postroces_and_sort(self,what,reverse):
        self_search_results=self.search_results
        def numeric_sort_value(value):
            try:
                return int(value)
            except (TypeError,ValueError):
                return 0

        #names_tuple,size,mtime,index

        if what=='data':
            self.search_results.sort(key = lambda x : x[0],reverse=reverse)
        elif what=='size':
            self.search_results.sort(key = lambda x : (x[0][0:-1],numeric_sort_value(x[1])),reverse=reverse)
            #self.search_results.sort(key = lambda x : x[1],reverse=reverse)
        elif what=='ctime':
            self.search_results.sort(key = lambda x : (x[0][0:-1],numeric_sort_value(x[2])),reverse=reverse)
            #self.search_results.sort(key = lambda x : x[2],reverse=reverse)
        else:
            print('error unknown sorting',what,reverse)

    #############################################################
    def _filesystem_is_loaded(self):
        return (
            self.decompressed_filestructure
            and all(
                hasattr(self,attribute_name)
                for attribute_name in (
                    'fs_names','fs_codes','fs_sizes','fs_times','fs_parents',
                )
            )
        )

    def prepare_info(self,include_occupancy=False,translate=None):
        tr=translate or (lambda text:text)
        info_row=lambda label,value: f'{tr(label):<32}: {value}'
        if include_occupancy and not self.load_header_info():
            include_occupancy=False

        bytes_to_str_mod = lambda x : bytes_to_str(x) if isinstance(x,int) else x

        info_list = []
        info_list_append = info_list.append

        info_list_med = []
        info_list_med_append = info_list_med.append

        self.txtinfo = 'init'
        self.txtinfo_basic = 'init-basic'
        self.txtinfo_short = 'init-short'
        self.txtinfo_medium = 'init-medium'
        cd_data=(0,0,0)

        try:
            file_size = stat(self.file_path).st_size
        except Exception as e:
            print('prepare_info stat error:%s' % e )
        else:
            self_header = self.header
            file_name = self.file_name

            local_time = strftime('%Y/%m/%d %H:%M:%S',localtime_catched(self_header.creation_time))

            info_list_append(info_row('Record Label',self_header.label))
            info_list_med_append(f'record label    : {self_header.label}')
            info_list_append(info_row('Scanned path',self_header.scan_path))
            info_list_med_append(f'scanned path    : {self_header.scan_path}')
            info_list_append(info_row('Creation host',f'{self_header.creation_host} ({self_header.creation_os})'))
            info_list_append(info_row('Creation time',local_time))

            info_list_med_append(f'creation time   : {local_time}')

            self.txtinfo_short = '\n'.join(info_list)
            self.txtinfo_basic = '\n'.join(info_list)

            threads_str = None
            try:
                threads_str= str(self_header.threads)
            except:
                pass

            info_list_append(info_row('Record file',file_name))
            info_list_append(info_row('File size',bytes_to_str(file_size)))
            info_list_append(info_row('Compression level',self_header.compression_level))
            if self_header.items_cd:
                info_list_append(info_row('CDE threads',threads_str))
            info_list_append(info_row('Scanned data size',bytes_to_str(self_header.scanned_size)))
            info_list_med_append(f'scanned data size: {bytes_to_str(self_header.scanned_size)}')
            info_list_append(info_row('Scanned files',fnumber(self_header.quant_files)))
            info_list_med_append(f'scanned files   : {fnumber(self_header.quant_files)}')
            info_list_append(info_row('Scanned folders',fnumber(self_header.quant_folders)))
            info_list_med_append(f'scanned folders : {fnumber(self_header.quant_folders)}')
            info_list_append(info_row('Version',self_header.data_format_version))
            info_list_med_append(f'version         : {self_header.data_format_version}')

            free_space=getattr(self_header,'free',None)
            if isinstance(free_space,int) and free_space>=0:
                info_list_append(info_row('Free space',bytes_to_str(free_space)))
                info_list_med_append(f'free space      : {bytes_to_str(free_space)}')

            if include_occupancy:
                info_list_append(info_row('Scan time',f'{round(self_header.scanning_time,2)}s'))
                if self_header.items_cd:
                    info_list_append(info_row('CDE time',f'{round(self_header.cde_stats_time_all,2)}s'))

            record_storage_stats=self._get_record_storage_stats() if include_occupancy else None
            if record_storage_stats is not None and not self._filesystem_is_loaded():
                record_storage_stats=None
            customdata_extracted_size=(
                self._get_customdata_extracted_size()
                if include_occupancy else self._customdata_extracted_size
            )
            if customdata_extracted_size is not None:
                info_list_med_append(f'custom data     : {bytes_to_str(customdata_extracted_size)}')
            else:
                info_list_med_append('custom data     : -')
            self.txtinfo_medium = '\n'.join(info_list_med)

            header_info_text=getattr(self_header,'info','').strip()
            if include_occupancy and header_info_text:
                info_list_append('')
                info_list_append(header_info_text)

            if not include_occupancy:
                loaded_fs_info='filesystem  - ' + ('loaded' if self.decompressed_filestructure else 'not loaded yet')
                loaded_cd_info='custom data - ' + ('not present' if not bool(self_header.items_cd) else 'loaded' if self.decompressed_customdata else 'not loaded yet')
                self.txtinfo_basic=self.txtinfo_basic + f'\n\n{loaded_fs_info}\n{loaded_cd_info}'
                self.txtinfo='\n'.join(info_list)
                return

            customdata_time = self.header.compression_time.get('cd',self.header.compression_time.get('customdata',0))

            cde_errors = 0
            try:
                #obsolete
                cde_errors = self_header.files_cde_errors_quant_all
            except:
                pass

            try:
                cde_errors = self_header.cde_errors_quant_all
            except:
                pass

            cd_data=record_storage_stats.get('cd',(0,0,0)) if record_storage_stats else (0,0,0)
            if include_occupancy:
                if record_storage_stats is None:
                    info_list_append('')
                    info_list_append('Record storage statistics are unavailable.')
                else:
                    if self_header.data_format_version in DATA_FORMAT_VERSION_CURRENT_LAYOUT:
                        info_list_append(info_row('Filesystem items',fnumber(max(0,len(self.fs_names)-1))))
                    else:
                        info_list_append(info_row('Unique file names',fnumber(self_header.items_names)))
                    references_cd=sum(bool(LUT_decode[code][4]) for code in self.fs_codes)
                    if cd_data[0] or self_header.items_cd or references_cd:
                        info_list_append(info_row('Custom data',f'{fnumber(self_header.items_cd)} {tr("Items")}, {fnumber(references_cd)} {tr("References")}'))
                    if cd_data[0] or cde_errors:
                        info_list_append(info_row('CDE errors',fnumber(cde_errors)))

                    info_list_append('')
                    main_top='┌'+'─'*16+'┬'+'─'*14+'┬'+'─'*14+'┬'+'─'*14+'┬'+'─'*22+'┐'
                    main_middle='├'+'─'*16+'┼'+'─'*14+'┼'+'─'*14+'┼'+'─'*14+'┼'+'─'*22+'┤'
                    main_bottom='└'+'─'*16+'┴'+'─'*14+'┴'+'─'*14+'┴'+'─'*14+'┴'+'─'*22+'┘'
                    info_list_append(main_top)
                    info_list_append(
                        f'│{tr("Internals"):<16}│{tr("Compressed"):>14}│{tr("Serialized"):>14}│{tr("Original"):>14}│{tr("Compression time"):>22}│'
                    )
                    info_list_append(main_middle)

                    h_data=record_storage_stats['header']
                    component_names=self._record_component_names
                    header_compressed=bytes_to_str_mod(h_data[0])
                    info_list_append(f'│{component_names.get("header","HEADER"):<16}│{header_compressed:>14}│{bytes_to_str_mod(h_data[1]):>14}│{bytes_to_str_mod(h_data[2]):>14}│{"":>22}│')
                    if (
                        'header_info' in record_storage_stats
                        and component_names.get('header_info')!='info (in header)'
                    ):
                        h_info_data=record_storage_stats['header_info']
                        info_list_append(f'│{component_names.get("header_info","HEADER_INFO"):<16}│{bytes_to_str_mod(h_info_data[0]):>14}│{bytes_to_str_mod(h_info_data[1]):>14}│{bytes_to_str_mod(h_info_data[2]):>14}│{"":>22}│')

                    if self_header.data_format_version in DATA_FORMAT_VERSION_CURRENT_LAYOUT:
                        for component_name in ('names','sizes','mtimes','parents','codes','cd_indexes'):
                            if component_name=='cd_indexes' and not self.cd_indexes:
                                continue
                            component_data=record_storage_stats.get(component_name,(0,0,0))
                            component_time=self_header.compression_time.get(component_name,0)

                            info_list_append(
                                f'│{component_names.get(component_name,component_name):<16}│'
                                f'{bytes_to_str_mod(component_data[0]):>14}│'
                                f'{bytes_to_str_mod(component_data[1]):>14}│'
                                f'{bytes_to_str_mod(component_data[2]):>14}│'
                                f'{(str(round(component_time,2)) + "s"):>22}│'
                            )
                    else:
                        fs_data=record_storage_stats['filestructure']
                        fn_data=record_storage_stats['filenames']
                        filestructure_time=self_header.compression_time['filestructure']
                        filenames_time=self_header.compression_time['filenames']
                        info_list_append(f'│{component_names.get("filestructure","filestructure"):<16}│{bytes_to_str_mod(fs_data[0]):>14}│{bytes_to_str_mod(fs_data[1]):>14}│{bytes_to_str_mod(fs_data[2]):>14}│{(str(round(filestructure_time,2)) + "s"):>22}│')
                        info_list_append(f'│{component_names.get("filenames","filenames"):<16}│{bytes_to_str_mod(fn_data[0]):>14}│{bytes_to_str_mod(fn_data[1]):>14}│{bytes_to_str_mod(fn_data[2]):>14}│{(str(round(filenames_time,2)) + "s"):>22}│')

                    if cd_data[0]:
                        info_list_append(f'│{component_names.get("cd","cd"):<16}│{bytes_to_str_mod(cd_data[0]):>14}│{bytes_to_str_mod(cd_data[1]):>14}│{bytes_to_str_mod(cd_data[2]):>14}│{(str(round(customdata_time,2)) + "s"):>22}│')
                    info_list_append(main_bottom)

                    if self_header.cde_list:
                        info_list_append('')
                        cde_top='┌'+'─'*16+'┬'+'─'*14+'┬'+'─'*22+'┬'+'─'*14+'┬'+'─'*22+'┬'+'─'*10+'┐'
                        cde_middle='├'+'─'*16+'┼'+'─'*14+'┼'+'─'*22+'┼'+'─'*14+'┼'+'─'*22+'┼'+'─'*10+'┤'
                        cde_bottom='└'+'─'*16+'┴'+'─'*14+'┴'+'─'*22+'┴'+'─'*14+'┴'+'─'*22+'┴'+'─'*10+'┘'
                        info_list_append(cde_top)
                        info_list_append(
                            f'│{tr("CDE Rules"):<16}│{tr("Size"):>14}│{tr("Unique items"):>22}│{tr("References"):>14}│{tr("Extraction time"):>22}│{tr("Errors"):>10}│'
                        )
                        info_list_append(cde_middle)
                        cde_stats_size=getattr(self_header,'cde_stats_size',{})
                        cde_stats_uniq=getattr(self_header,'cde_stats_uniq',{})
                        cde_stats_refs=getattr(self_header,'cde_stats_refs',{})
                        cde_stats_time=getattr(self_header,'cde_stats_time',{})
                        files_cde_errors_quant=getattr(self_header,'files_cde_errors_quant',{})
                        for nr in range(len(self_header.cde_list)):
                            rule_size=cde_stats_size.get(nr,0)
                            if not isinstance(rule_size,int):
                                rule_size=0
                            info_list_append(
                                f'│{(tr("Rule") + " " + str(nr)):<16}│'
                                f'{bytes_to_str(rule_size):>14}│'
                                f'{fnumber(cde_stats_uniq.get(nr,0)):>22}│'
                                f'{fnumber(cde_stats_refs.get(nr,0)):>14}│'
                                f'{(str(round(cde_stats_time.get(nr,0),2)) + "s"):>22}│'
                                f'{fnumber(files_cde_errors_quant.get(nr,0)):>10}│'
                            )
                        info_list_append(cde_bottom)

            try:
                if self_header.cde_list:
                    info_list_append('')
                    info_list_append(f'{tr("Custom Data Extractors and rules")}:')
                    box_width=101  # The complete frame is 105 characters, like the CDE table above.
                    for nr,(expressions,use_smin,smin_int,use_smax,smax_int,executable,parameters,shell,timeout,crc) in enumerate(self_header.cde_list):
                        command=' '.join(part for part in (executable,parameters,f'({tr("Shell")})' if shell else '') if part)
                        min_size=bytes_to_str(smin_int) if use_smin else ''
                        max_size=bytes_to_str(smax_int) if use_smax else ''
                        extensions=', '.join(expressions) if expressions else ''
                        rule_fields=(
                            (tr('Minimum size'),min_size),
                            (tr('Maximum size'),max_size),
                            (tr('Command'),command),
                            (tr('Timeout'),str(timeout) + 's' if timeout else ''),
                            (tr('File extensions'),extensions),
                        )
                        label_width=max(len(label) for label,_ in rule_fields)
                        value_width=98-label_width
                        rule_rows=[]
                        for label,value in rule_fields:
                            if label == tr('File extensions') and value:
                                value_lines=[]
                                line=''
                                for extension in expressions:
                                    extension_parts=[extension[index:index+value_width] for index in range(0,len(extension),value_width)]
                                    for part_index,extension_part in enumerate(extension_parts):
                                        separator=', ' if part_index==0 and line else ''
                                        if line and len(line)+len(separator)+len(extension_part)>value_width:
                                            value_lines.append(line+',')
                                            line=''
                                            separator=''
                                        elif separator:
                                            line+=separator
                                        if line and len(line)+len(extension_part)>value_width:
                                            value_lines.append(line)
                                            line=''
                                        line+=extension_part
                                if line:
                                    value_lines.append(line)
                                rule_rows.extend((label if index==0 else '',line) for index,line in enumerate(value_lines))
                            else:
                                value_lines=[value[index:index+value_width] for index in range(0,len(value),value_width)] if value else ['']
                                rule_rows.extend((label if index==0 else '',line) for index,line in enumerate(value_lines))
                        heading=f' {tr("Rule")} {nr} '
                        left_border='─'*(label_width+2)
                        right_border='─'*(value_width+2)
                        info_list_append('┌'+left_border+'┬'+right_border+'┐')
                        info_list_append('│'+heading.ljust(box_width+2)+'│')
                        info_list_append('├'+left_border+'┼'+right_border+'┤')
                        for label,value in rule_rows:
                            info_list_append(f'│ {label:<{label_width}} │ {value:<{value_width}} │')
                        info_list_append('└'+'─'*(label_width+2)+'┴'+'─'*(value_width+2)+'┘')
                        if nr < len(self_header.cde_list)-1:
                            info_list_append('')
            except Exception as EE:
                print('record:',file_name,' error:',str(EE))

            occupancy_stats=self._get_occupancy_stats() if include_occupancy else None

            loaded_fs_info = 'filesystem  - ' + ('loaded' if self.decompressed_filestructure else 'not loaded yet')
            loaded_cd_info = 'custom data - ' + ('not present' if not bool(self_header.items_cd) else 'loaded' if self.decompressed_customdata else 'not loaded yet')

            info_list_append('')
            info_list_append(loaded_cd_info)

            info_list_append('')
            info_list_append('history:')
            for hist_entry in self_header.history_stack:
                line_list = []

                try:
                    hist_code = hist_entry[0]
                    hist_time = hist_entry[1]

                    line_list.extend([hist_code_2_str[hist_code],strftime('%Y/%m/%d %H:%M:%S',localtime_catched(hist_time))])

                    if hist_code==CREATION_CODE:
                        pass
                    elif hist_code==EXPORT_CODE:
                        line_list.append(hist_entry[2])
                    elif hist_code==IMPORT_CODE:
                        line_list.append(hist_entry[2])
                    elif hist_code==REPACK_CODE:
                        line_list.append(f'lab:{hist_entry[2]}')
                        line_list.append(f'compr:{hist_entry[3]}')
                        line_list.append(f'cd:{"Yes" if hist_entry[4] else "No"}')
                    else:
                        line_list.append(f'unknown code:{hist_code}')

                except Exception as he:
                    line_list.append(str(he))

                info_list_append('  ' + ' '.join(line_list))
            self.txtinfo_basic = self.txtinfo_basic + f'\n\n{loaded_fs_info}\n{loaded_cd_info}'

            if include_occupancy:
                if occupancy_stats is None:
                    info_list_append('')
                    info_list_append('Files extensions statistics are unavailable (filesystem could not be loaded).')
                else:
                    ext_stats,ext_stats_size=occupancy_stats
                    stats_column_widths=(12,12,14)
                    stats_table_width=sum(stats_column_widths)+len(stats_column_widths)*2+len(stats_column_widths)+1

                    def format_extension_stats(title,entries):
                        size_width,quantity_width,extension_width=stats_column_widths
                        border_top='┌'+'─'*(stats_table_width-2)+'┐'
                        border_middle='├'+'─'*(size_width+2)+'┼'+'─'*(quantity_width+2)+'┼'+'─'*(extension_width+2)+'┤'
                        border_bottom='└'+'─'*(size_width+2)+'┴'+'─'*(quantity_width+2)+'┴'+'─'*(extension_width+2)+'┘'
                        table_lines=[
                            border_top,
                            '│'+title.center(stats_table_width-2)+'│',
                            border_middle,
                            f'│ {"Size":^{size_width}} │ {"Quantity":^{quantity_width}} │ {"Extension":^{extension_width}} │',
                        ]
                        table_lines.append(border_middle)
                        for size_value,quantity_value,extension in entries:
                            extension_lines=[extension[index:index+extension_width] for index in range(0,len(extension),extension_width)] or ['']
                            for index,extension_line in enumerate(extension_lines):
                                size_text=size_value if index==0 else ''
                                quantity_text=quantity_value if index==0 else ''
                                table_lines.append(f'│ {size_text:>{size_width}} │ {quantity_text:>{quantity_width}} │ {extension_line:<{extension_width}} │')
                        table_lines.append(border_bottom)
                        return table_lines

                    quantity_entries=[
                        (bytes_to_str(ext_stats_size.get(ext,0)),fnumber(ext_stat),ext)
                        for ext,ext_stat in sorted(ext_stats.items(),key=lambda x:x[1],reverse=True)
                    ]
                    space_entries=[
                        (bytes_to_str(ext_stat),fnumber(ext_stats.get(ext,0)),ext)
                        for ext,ext_stat in sorted(ext_stats_size.items(),key=lambda x:x[1],reverse=True)
                    ]
                    quantity_table=format_extension_stats('Files extensions statistics by quantity',quantity_entries)
                    space_table=format_extension_stats('Files extensions statistics by space',space_entries)
                    info_list_append('')
                    for line_index in range(max(len(quantity_table),len(space_table))):
                        quantity_line=quantity_table[line_index] if line_index<len(quantity_table) else ' '*stats_table_width
                        space_line=space_table[line_index] if line_index<len(space_table) else ''
                        info_list_append(quantity_line+'   '+space_line)

        self.txtinfo = '\n'.join(info_list)

    def _get_occupancy_stats(self):
        if self._occupancy_stats is not None:
            return self._occupancy_stats

        if not self._filesystem_is_loaded() and not self.decompress_filestructure():
            return None
        if not self._filesystem_is_loaded():
            return None

        ext_stats=defaultdict(int)
        ext_stats_size=defaultdict(int)
        fs_names=self.fs_names
        fs_codes=self.fs_codes
        fs_sizes=self.fs_sizes
        lut_decode=LUT_decode
        pathlib_path=pathlib_Path
        for name,code,size in zip(fs_names,fs_codes,fs_sizes):
            is_file=lut_decode[code][1]
            is_symlink=lut_decode[code][2]
            if not is_file:
                continue

            extension=pathlib_path(name).suffix
            ext_stats[extension]+=1
            if not is_symlink and size>=0:
                ext_stats_size[extension]+=size

        self._occupancy_stats=(dict(ext_stats),dict(ext_stats_size))
        return self._occupancy_stats

    def _decode_component(self,zip_file,component_name,decompressor=None,collect_stats=False):
        decompressor=decompressor or ZstdDecompressor()
        compressed=zip_file.read(component_name)
        serialized=decompressor.decompress(compressed)
        if self.header.data_format_version in DATA_FORMAT_VERSION_CURRENT_LAYOUT:
            data=unpackb(serialized,strict_map_key=False)
        else:
            data=loads(serialized)
        data=record_data_to_tuples(data)
        stats=(len(compressed),len(serialized),asizeof(data)) if collect_stats else None
        return data,stats

    def _read_filesystem_storage_stats(self):
        storage_stats={}
        legacy_format=self.header.data_format_version not in DATA_FORMAT_VERSION_CURRENT_LAYOUT
        try:
            with ZipFile(self.file_path,"r") as zip_file:
                if legacy_format:
                    component_names=('filestructure','filenames')
                else:
                    component_names=record_data_fields
                for component_name in component_names:
                    source_name=record_component_name(zip_file,component_name)
                    if source_name is None and component_name=='cd_indexes':
                        storage_stats[component_name]=(0,0,0)
                        continue
                    source_name=source_name or component_name
                    _,storage_stats[component_name]=self._decode_component(zip_file,source_name,collect_stats=True)
        except Exception as exc:
            print(f'file:{self.file_path}, ERROR reading storage statistics:{exc}')
            return None
        return storage_stats

    def _get_record_storage_stats(self):
        if not self._filesystem_is_loaded():
            if not self.decompress_filestructure(
                collect_storage_stats=self._filesystem_storage_stats is None,
            ):
                return None
            if not self._filesystem_is_loaded():
                return None

        if self._record_storage_stats is not None:
            return self._record_storage_stats

        if self._filesystem_storage_stats is None:
            self._filesystem_storage_stats=self._read_filesystem_storage_stats()

        if self._filesystem_storage_stats is None:
            return None

        storage_stats=dict(self._filesystem_storage_stats)
        legacy_format=self.header.data_format_version not in DATA_FORMAT_VERSION_CURRENT_LAYOUT
        try:
            with ZipFile(self.file_path,"r") as zip_file:
                archive_names=set(zip_file.namelist())
                header_component=next(
                    (
                        name for name in archive_names
                        if name==f'header.{self.header.data_format_version}'
                    ),
                    'header' if legacy_format else 'HEADER',
                )
                component_names={'header':header_component}
                if 'info' in archive_names:
                    component_names['header_info']='info'
                elif 'HEADER_INFO' in archive_names:
                    component_names['header_info']='HEADER_INFO'
                if legacy_format:
                    component_names.update(filestructure='filestructure',filenames='filenames')
                else:
                    component_names.update({
                        name:record_component_name(zip_file,name) or name
                        for name in record_data_fields
                    })
                if cd_component:=record_component_name(zip_file,'cd'):
                    component_names['cd']=cd_component
                self._record_component_names=component_names

                if self.header.items_cd:
                    customdata,storage_stats['cd']=self._decode_component(
                        zip_file,
                        cd_component,
                        collect_stats=True,
                    )
                    self._customdata_extracted_size=self._measure_customdata_size(customdata)
                else:
                    storage_stats['cd']=(0,0,0)
                    self._customdata_extracted_size=0

                header_entry=header_component
                compressed=zip_file.read(header_entry)
                if header_entry.startswith('header.'):
                    serialized=ZstdDecompressor().decompress(compressed)
                    data=unpackb(serialized,strict_map_key=False)
                    if isinstance(data,dict) and isinstance(data.get('header'),dict) and isinstance(data.get('info'),dict):
                        storage_stats['header']=(
                            len(compressed),
                            len(serialized),
                            asizeof(data),
                        )
                    else:
                        storage_stats['header']=(len(compressed),len(serialized),asizeof(data))
                elif legacy_format:
                    serialized=ZstdDecompressor().decompress(compressed)
                    data=loads(serialized)
                    storage_stats['header']=(len(compressed),len(serialized),asizeof(data))
                else:
                    serialized=compressed
                    data=unpackb(serialized,strict_map_key=False)
                    storage_stats['header']=(len(compressed),len(serialized),asizeof(data))

                if (
                    self.header.data_format_version==DATA_FORMAT_VERSION
                    and 'header_info' not in storage_stats
                    and 'header_info' in component_names
                ):
                    header_info_entry=component_names['header_info']
                    header_info_compressed=zip_file.read(header_info_entry)
                    if header_info_entry=='info':
                        header_info_serialized=ZstdDecompressor().decompress(header_info_compressed)
                        header_info=unpackb(header_info_serialized,strict_map_key=False)
                    else:
                        header_info_serialized=header_info_compressed
                        header_info=unpackb(header_info_serialized,strict_map_key=False)
                    storage_stats['header_info']=(
                        len(header_info_compressed),
                        len(header_info_serialized),
                        asizeof(header_info),
                    )
        except Exception as exc:
            print(f'file:{self.file_path}, ERROR reading storage statistics:{exc}')
            return None

        self._record_storage_stats=storage_stats
        return self._record_storage_stats

    def has_cd(self):
        return bool(self.header.items_cd)

    @staticmethod
    def _measure_customdata_size(customdata):
        return sum(
            asizeof(item[2] if isinstance(item,(tuple,list)) and len(item)>2 else item)
            for item in customdata
        )

    def _measure_customdata_entries_size(self):
        if not self.header.items_cd:
            return 0
        try:
            if self.decompressed_customdata:
                customdata=self.customdata
            else:
                with ZipFile(self.file_path,"r") as zip_file:
                    cd_component=record_component_name(zip_file,'cd')
                    customdata,_stats=self._decode_component(zip_file,cd_component)
            return sum(asizeof(item) for item in customdata)
        except Exception as exc:
            print(f'file:{self.file_path}, ERROR measuring Custom Data entry sizes:{exc}')
            return None

    def _get_customdata_extracted_size(self):
        if self._customdata_extracted_size is not None:
            return self._customdata_extracted_size
        if not self.header.items_cd:
            self._customdata_extracted_size=0
            return 0
        try:
            if self.decompressed_customdata:
                customdata=self.customdata
            else:
                with ZipFile(self.file_path,"r") as zip_file:
                    cd_component=record_component_name(zip_file,'cd')
                    customdata,_stats=self._decode_component(zip_file,cd_component)
            self._customdata_extracted_size=self._measure_customdata_size(customdata)
            return self._customdata_extracted_size
        except Exception as exc:
            print(f'file:{self.file_path}, ERROR measuring custom data size:{exc}')
            return None

    decompressed_filestructure = False
    def decompress_filestructure(self,collect_storage_stats=False):
        if not self._filesystem_is_loaded():
            self.decompressed_filestructure=False
            try:
                filesystem_storage_stats={}
                with ZipFile(self.file_path, "r") as zip_file:
                    decompressor = ZstdDecompressor()

                    if self.header.data_format_version in DATA_FORMAT_VERSION_CURRENT_LAYOUT:
                        for component_name,attribute_name in record_filesystem_components:
                            source_name=record_component_name(zip_file,component_name) or component_name
                            data,stats=self._decode_component(zip_file,source_name,decompressor,collect_storage_stats)
                            setattr(self,attribute_name,data)
                            if collect_storage_stats:
                                filesystem_storage_stats[component_name]=stats
                        index_component=record_component_name(zip_file,'cd_indexes')
                        if index_component:
                            index_data,stats=self._decode_component(zip_file,index_component,decompressor,collect_storage_stats)
                            filesystem_data={'cd_indexes':index_data}
                            if collect_storage_stats:
                                filesystem_storage_stats['cd_indexes']=stats
                        else:
                            filesystem_data={'cd_indexes':{}}
                        filesystem_data.update({
                            component_name:getattr(self,attribute_name)
                            for component_name,attribute_name in record_filesystem_components
                        })
                        filesystem_data=filesystem_data_with_root(filesystem_data)
                        for component_name,attribute_name in record_filesystem_components:
                            setattr(self,attribute_name,filesystem_data[component_name])
                        self.cd_indexes=filesystem_data['cd_indexes']

                    else:
                        filestructure,filestructure_stats=self._decode_component(zip_file,'filestructure',decompressor,collect_storage_stats)
                        filenames,filenames_stats=self._decode_component(zip_file,'filenames',decompressor,collect_storage_stats)
                        self.filestructure=filestructure
                        self.filenames=filenames

                        if collect_storage_stats:
                            filesystem_storage_stats['filestructure']=filestructure_stats
                            filesystem_storage_stats['filenames']=filenames_stats

                        self.filestructure_old2new(self.filestructure,self.filenames)

                    self.parents2children_conv()

                    del decompressor

                self.decompressed_filestructure = True
                if collect_storage_stats:
                    self._filesystem_storage_stats=filesystem_storage_stats
                self.prepare_info()

                return True
            except Exception as df_exc:
                print(f'file:{self.file_path}, ERROR:{df_exc}')
                return False

        return False

    def unload_filestructure(self):
        self.decompressed_filestructure = False
        for attribute_name in (
            'fs_names','fs_codes','fs_sizes','fs_times','fs_parents',
            'fs_children','cd_indexes','filenames',
        ):
            if hasattr(self,attribute_name):
                delattr(self,attribute_name)
        gc_collect()
        self.filestructure = ()
        self.prepare_info()

    decompressed_customdata = False
    def decompress_customdata(self):
        if not self.load_header_info():
            return False
        if not self.decompressed_customdata:
            with ZipFile(self.file_path, "r") as zip_file:
                try:
                    cd_component=record_component_name(zip_file,'cd')
                    customdata,_=self._decode_component(zip_file,cd_component)
                    self.customdata=customdata
                    self._customdata_extracted_size=self._measure_customdata_size(self.customdata)
                except:
                    self.customdata=()
                    self._customdata_extracted_size=0
                gc_collect()

            self.decompressed_customdata = True
            self.prepare_info()

            return True

        return False

    def unload_customdata(self):
        self.decompressed_customdata = False
        if hasattr(self,'customdata'):
            del self.customdata
        gc_collect()
        self.customdata = ()
        self.prepare_info()
