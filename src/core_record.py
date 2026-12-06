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

class LibrerRecord:
    def __init__(self,label=None,scan_path=None):
        self.header = Header(label,scan_path)

        self.filestructure = ()
        self.customdata = []
        self.filenames = []

        self.find_results = []

        self.abort_action = False

        self.file_name = ''
        self.file_path = ''

    def find_results_clean(self):
        self.find_results = []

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

    def load(self,file_path):
        self.file_path = file_path
        self.file_name = basename(normpath(file_path))

        try:
            with ZipFile(file_path, "r") as zip_file:
                try:
                    header_ser = zip_file.read('HEADER')
                    header_dict = unpackb( header_ser,strict_map_key=False )
                    self.header = Header()
                    self.header.__dict__.update(header_dict)

                    self.header.zipinfo["header"]=(asizeof(header_ser),asizeof(header_ser),asizeof(self.header))

                    if self.header.data_format_version != DATA_FORMAT_VERSION:
                        return f'loading "{file_path}" error: incompatible data format version: {self.header.data_format_version} vs {DATA_FORMAT_VERSION}'

                except Exception as e_h:
                    #print('no HEADER: ',file_path, DATA_FORMAT_VERSION,e_h)
                    header_ser_compr = zip_file.read('header')
                    header_ser = ZstdDecompressor().decompress(header_ser_compr)

                    self.header = loads( header_ser )
                    self.header.zipinfo["header"]=(asizeof(header_ser_compr),asizeof(header_ser),asizeof(self.header))

                    if self.header.data_format_version != DATA_FORMAT_VERSION_OLD:
                        return f'loading "{file_path}" error: incompatible data format version (old): {self.header.data_format_version} vs {DATA_FORMAT_VERSION_OLD}'

            try:
                self.prepare_info()
            except Exception as e_pi:
                #print(f'{e_pi=}')
                return (f'{e_pi=}')

        except Exception as e:
            return f'loading "{file_path}" error: "{e}"'

        return False

    def save(self,print_func,file_path=None,compression_level=9):
        self_header = self.header

        if file_path:
            self.file_name = basename(normpath(file_path))
        else:
            self.file_name = f'{self.header.rid}{safe_filename(self.header.label)}.dat'
            file_path = sep.join([self.db_dir,self.file_name])

        self.file_path = file_path

        self_header.compression_level = compression_level

        def compress_with_header_update_wrapp(zip_file_par,data,datalabel=None,write_raw=False):
            compress_with_header_update(self_header,data,compression_level,datalabel,zip_file_par,write_raw)

        # Diagnostic archives can be large and require extra compression time.
        # Set LIBRER_SAVE_DIAGNOSTIC_ARCHIVES to 1/true/yes/on to create them.
        save_diagnostic_archives = environ.get('LIBRER_SAVE_DIAGNOSTIC_ARCHIVES', '').strip().lower() in ('1', 'true', 'yes', 'on')

        if save_diagnostic_archives:
            #TODO
            #bez tego jest blad generacji aktualego naglowka
            #naglowek generowac per wersja
            with ZipFile(file_path+'.org.zip', "w") as zip_file:
                compress_with_header_update_wrapp(zip_file,self.filestructure,'filestructure')
                compress_with_header_update_wrapp(zip_file,self.filenames,'filenames')

                if self.customdata:
                    compress_with_header_update_wrapp(zip_file,self.customdata,'customdata')
                else:
                    self_header.zipinfo['customdata'] = (0,0,0)

                compress_with_header_update_wrapp(zip_file,self_header.__dict__)

        ############################################
        for raw in ((False, True) if save_diagnostic_archives else (False,)):
            with ZipFile(file_path+ ('.raw.zip' if raw else ''), "w") as zip_file:
                for component_name in record_data_fields:
                    compress_with_header_update_wrapp(zip_file,getattr(self,component_name),component_name,raw)

                if self.customdata:
                    compress_with_header_update_wrapp(zip_file,self.customdata,'customdata',raw)
                else:
                    self_header.zipinfo['customdata'] = (0,0,0)

                compress_with_header_update_wrapp(zip_file,self_header.__dict__)
        ############################################

        #self.filenames,self.filestructure = self.filestructure_new2old_data()

        #########

        self.prepare_info()

        print_func(('save','finished'),True)

    def scan(self,print_func,abort_list,cde_list,check_dev=True,include_hidden=False,exclude_str=None):
        sum_size = 0
        quant_files = 0
        quant_folders = 0

        self.header.ext_stats=defaultdict(int)
        self.header.ext_stats_size=defaultdict(int)
        self.header.files_cde_size_sum=0

        # Reserve index zero for the record root. Every scanned entry is added
        # directly to the indexed representation; no recursive scan_data tree
        # is constructed.
        self.fs_names=['']
        self.fs_codes=[LUT_encode[(True,False,False,False,False,True,False,False,False,False)]]
        self.fs_sizes=[0]
        self.fs_times=[0]
        self.fs_cd_nrs=[None]
        self.fs_parents=[-1]
        self.scan_cd_info={}
        self._scan_packed=False

        #########################
        time_start = perf_counter()
        filenames_set=set()
        filenames_set_add = filenames_set.add

        if windows:
            exclude_str=(exclude_str or '').upper()

        exclude=tuple(exclude_str.split(';' if windows else ':')) if exclude_str else None

        path_join_loc = path_join
        LUT_encode_loc = LUT_encode
        cde_list_loc = cde_list
        customdata_pool={}
        self.customdata_pool=customdata_pool
        self.customdata_pool_index=0
        self.cd_stat=[0]*len(cde_list_loc)
        self_header_scan_path=self.header.scan_path

        self_header_ext_stats = self.header.ext_stats
        self_header_ext_stats_size = self.header.ext_stats_size

        def collect_cde_candidate(scan_index,entry_name,parent_relpath,size,is_dir,is_symlink,is_bind):
            if not cde_list_loc or is_dir or is_symlink or is_bind:
                return

            full_file_path=normpath(abspath(sep.join([self_header_scan_path,parent_relpath,entry_name]))).replace('/',sep)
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
                    if fnmatch(full_file_path,expr):
                        subpath=sep.join([parent_relpath,entry_name]) if parent_relpath else entry_name
                        customdata_pool[self.customdata_pool_index]=(scan_index,subpath,rule_nr,size)
                        self.customdata_pool_index+=1
                        self.cd_stat[rule_nr]+=1
                        self.header.files_cde_size_sum+=size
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
                with scandir(path) as res:
                    local_folder_size = 0
                    local_folder_files_count = 0
                    local_folder_folders_count = 0

                    for entry in res:
                        if include_hidden or (not is_hidden(entry)):
                            entry_name = entry.name

                            entry_name_to_check = entry_name.upper() if windows else entry_name
                            if (not bool(exclude) or all([not fnmatch(entry_name_to_check,exclude_elem) for exclude_elem in exclude]) ):
                                subitems+=1
                                if any(abort_list) :
                                    break

                                filenames_set_add(entry_name)

                                is_dir,is_file,is_symlink = entry.is_dir(),entry.is_file(),entry.is_symlink()

                                ext=pathlib_Path(entry).suffix

                                if is_file:
                                    self_header_ext_stats[ext]+=1

                                scan_index=None
                                try:
                                    stat_res = stat(entry)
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
                                    scan_index=len(self.fs_names)
                                    self.fs_names.append(entry_name)
                                    self.fs_codes.append(code)
                                    self.fs_sizes.append(size)
                                    self.fs_times.append(mtime)
                                    self.fs_cd_nrs.append(None)
                                    self.fs_parents.append(parent_index)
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
                                            scan_index=len(self.fs_names)
                                            self.fs_names.append(entry_name)
                                            self.fs_codes.append(code)
                                            self.fs_sizes.append(0)
                                            self.fs_times.append(mtime)
                                            self.fs_cd_nrs.append(None)
                                            self.fs_parents.append(parent_index)
                                            try:
                                                child_relpath=sep.join([parent_relpath,entry_name]) if parent_relpath else entry_name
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
                                            self_header_ext_stats_size[ext]+=size

                                            local_folder_size += size

                                        local_folder_files_count += 1

                                    if scan_index is None:
                                        code=LUT_encode_loc[(is_dir,is_file,is_symlink,is_bind,False,has_files,False,False,False,False)]
                                        scan_index=len(self.fs_names)
                                        self.fs_names.append(entry_name)
                                        self.fs_codes.append(code)
                                        self.fs_sizes.append(size)
                                        self.fs_times.append(mtime)
                                        self.fs_cd_nrs.append(None)
                                        self.fs_parents.append(parent_index)
                                    else:
                                        code=LUT_encode_loc[(is_dir,is_file,is_symlink,is_bind,False,has_files,False,False,False,False)]
                                        self.fs_codes[scan_index]=code
                                        self.fs_sizes[scan_index]=size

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

        self_header = self.header
        self_header.sum_size = sum_size
        self_header.quant_files = quant_files
        self_header.quant_folders = quant_folders

        time_end = perf_counter()

        try:
            self.header.free=disk_usage(self.header.scan_path).free
        except Exception as e:
            # Network, removable, or permission-restricted Windows paths may
            # be scannable even when free-space lookup is unavailable.
            print_func(('info',f'disk usage unavailable for {self.header.scan_path}: {e}'),True)
            self.header.free=-1

        self.header.scanning_time = time_end-time_start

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

        threads=max_subprocesses
        print_func( ('info',f'custom data extraction {max_subprocesses=}...'),True)

        self_header.files_cde_quant = 0
        self_header.files_cde_size = 0
        self_header.cde_size_extracted = 0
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
        timeout_semi_list_per_thread = { thread_index:[None] for thread_index in range(threads) }
        self.killed = { thread_index:False for thread_index in range(threads) }

        thread_index = 0
        for val_tuple in self.customdata_pool.values():
            customdata_pool_per_thread[thread_index].append(val_tuple)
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

                self.scan_cd_info[scan_index]=new_elem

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
        self_header.cde_size_extracted = cde_size_extracted

        self_header.cde_stats_time_all = perf_counter()-time_start_all

        print_func( ('info','Custom data extraction finished. Merging ...'),True)

        customdata_helper={}
        cd_index=0
        self_customdata_append = self.customdata.append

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
                new_elem = self.scan_cd_info[scan_index]
                cd_field = new_elem[CD_DATA_ID_loc]

                try:
                    used_cd_index = customdata_helper[cd_field]
                    new_elem[CD_INDEX_ID_loc]=used_cd_index
                except:
                    customdata_helper[cd_field] = new_elem[CD_INDEX_ID_loc] = cd_index
                    cd_index+=1

                    self_customdata_append(cd_field)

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
                self.header.references_names+=1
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
                        self.header.references_cd+=1
                        sub_list_elem.append( cd_index )

                    sub_list.append( tuple(sub_list_elem) )

                except Exception as e:
                    #self.log.error('tupelize_rec error:%s',e )
                    results_queue_put(f'tupelize_rec error:{e}' )
                    #print('tupelize_rec error:',e,' entry_name:',entry_name)

        return tuple(sorted(sub_list,key = lambda x : x[1:4]))
    #############################################################

    def pack_data(self,results_queue_put):
        if getattr(self,'_scan_packed',False):
            return

        LUT_encode_loc=LUT_encode
        self_header=self.header
        self_header.references_names=max(0,len(self.fs_names)-1)
        self_header.references_cd=0

        # Apply CDE results to their existing nodes, then sort sibling indices
        # with the same code/size/time key used by the former tuple converter.
        children_by_parent=defaultdict(list)
        for index,parent_index in enumerate(self.fs_parents):
            if parent_index>=0:
                children_by_parent[parent_index].append(index)

        for index in range(1,len(self.fs_names)):
            try:
                is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,cd_aborted,cd_empty,aux2=LUT_decode[self.fs_codes[index]]
                info_dict=self.scan_cd_info.get(index,{})
                has_cd=CD_OK_ID in info_dict
                cd_ok=bool(info_dict.get(CD_OK_ID,False))
                cd_aborted=bool(info_dict.get(CD_ABORTED_ID,False))
                cd_empty=bool(info_dict.get(CD_EMPTY_ID,False))
                self.fs_cd_nrs[index]=info_dict.get(CD_INDEX_ID) if has_cd else None
                if has_cd:
                    self_header.references_cd+=1
                self.fs_codes[index]=LUT_encode_loc[(is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,cd_aborted,cd_empty,aux2)]
            except Exception as e:
                results_queue_put(f'pack_data error:{e}')

        for children in children_by_parent.values():
            children.sort(key=lambda index:(self.fs_codes[index],self.fs_sizes[index],self.fs_times[index]))

        order=[0] if self.fs_names else []
        stack=[0] if self.fs_names else []
        while stack:
            parent_index=stack.pop()
            children=children_by_parent.get(parent_index,())
            order.extend(children)
            subfolders=[index for index in children if children_by_parent.get(index)]
            stack.extend(reversed(subfolders))

        if len(order)!=len(self.fs_names):
            results_queue_put(f'pack_data error:unreachable nodes {len(self.fs_names)-len(order)}')
            return

        old_to_new={old_index:new_index for new_index,old_index in enumerate(order)}
        self.fs_names=tuple(self.fs_names[index] for index in order)
        self.fs_codes=tuple(self.fs_codes[index] for index in order)
        self.fs_sizes=tuple(self.fs_sizes[index] for index in order)
        self.fs_times=tuple(self.fs_times[index] for index in order)
        self.fs_cd_nrs=tuple(self.fs_cd_nrs[index] for index in order)
        self.fs_parents=tuple(-1 if self.fs_parents[index]<0 else old_to_new[self.fs_parents[index]] for index in order)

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
        self.fs_cd_nrs=tuple(cd_nr_list)

    ##########################
    def parents2children_conv(self):
        fs_children=defaultdict(list)

        for index,parent_index in enumerate(self.fs_parents):
            fs_children[parent_index].append(index)

        self.fs_children={}

        for index in range(len(self.fs_parents)):
            self.fs_children[index]=tuple(fs_children.get( index,[] ) )
        #print(f'{self.fs_children=}')

    ##########################
    def filestructure_new2old_data(self):
        children_of_parent=defaultdict(list)

        LUT_decode_loc = LUT_decode

        for index,(name,code,size,mtime,cd_nr,parent) in enumerate(zip(self.fs_names,self.fs_codes,self.fs_sizes,self.fs_times,self.fs_cd_nrs,self.fs_parents)):
            children_of_parent[parent].append( (index,name,code,size,mtime,cd_nr) )

        new_filenames=list(sorted(set(self.fs_names)))
        new_filenames_index = new_filenames.index

        def get_data_level(parent_index):
            res_dict={}
            res_dict_index=0

            for (index,name,code,size,mtime,cd_nr) in children_of_parent[parent_index]:
                is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,cd_aborted,cd_empty,aux2 = LUT_decode_loc[code]
                name_nr = new_filenames_index(name)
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

            self.header.references_names=0
            self.header.references_cd=0

            code = LUT_encode[ (is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,False,False,False) ]
            new_filestructure = (0,code,size,mtime,get_data_level(0))
        except Exception as de:
            new_filestructure=[]
            print("#get_data_level failed:",str(de))

        return new_filenames,new_filestructure

    ########################################################################################

    def find_items(self,
            print_func,
            size_min,size_max,
            timestamp_min,timestamp_max,
            name_search_kind,name_func_to_call,
            cd_search_kind,cd_func_to_call,
            type_folders,type_files,
            print_info_fn):

        self.decompress_filestructure()

        search_progress = 0

        if cd_search_kind!='dont':
            self.decompress_customdata()

        LUT_decode_loc = LUT_decode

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
        for index,(name,code,size,mtime,cd_nr,parent) in enumerate(zip(self.fs_names,self.fs_codes,self.fs_sizes,self.fs_times,self.fs_cd_nrs,self.fs_parents)):
            search_progress +=1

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
                                print_info_fn(f'find_items(1a):{e}' )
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
                            print_info_fn(f'find_items(1b):{e}' )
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
                                print_info_fn(f'find_items(2):{e}' )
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

        print_func( (search_progress,) )

    def find_items_postroces_and_sort(self,what,reverse):
        self_find_results=self.find_results

        #names_tuple,size,mtime,index

        if what=='data':
            self.find_results.sort(key = lambda x : x[0],reverse=reverse)
        elif what=='size':
            self.find_results.sort(key = lambda x : (x[0][0:-1],x[1]),reverse=reverse)
            #self.find_results.sort(key = lambda x : x[1],reverse=reverse)
        elif what=='ctime':
            self.find_results.sort(key = lambda x : (x[0][0:-1],x[2]),reverse=reverse)
            #self.find_results.sort(key = lambda x : x[2],reverse=reverse)
        else:
            print('error unknown sorting',what,reverse)

    #############################################################
    def prepare_info(self):
        bytes_to_str_mod = lambda x : bytes_to_str(x) if isinstance(x,int) else x

        info_list = []
        info_list_append = info_list.append

        info_list_med = []
        info_list_med_append = info_list_med.append

        self.txtinfo = 'init'
        self.txtinfo_basic = 'init-basic'
        self.txtinfo_short = 'init-short'
        self.txtinfo_medium = 'init-medium'

        try:
            file_size = stat(self.file_path).st_size
        except Exception as e:
            print('prepare_info stat error:%s' % e )
        else:
            self_header = self.header
            file_name = self.file_name

            local_time = strftime('%Y/%m/%d %H:%M:%S',localtime_catched(self_header.creation_time))

            info_list_append(f'record label    : {self_header.label}')
            info_list_med_append(f'record label    : {self_header.label}')

            info_list_append('')
            info_list_append(f'creation host   : {self_header.creation_host} ({self_header.creation_os})')
            info_list_append(f'creation time   : {local_time}')
            info_list_append(f'file name       : {file_name}')

            info_list_med_append(f'creation time   : {local_time}')

            self.txtinfo_short = '\n'.join(info_list)
            self.txtinfo_basic = '\n'.join(info_list)

            threads_str = None
            try:
                threads_str= str(self_header.threads)
            except:
                pass

            info_list_append(f'record file     : {file_name} ({bytes_to_str(file_size)}, compression level:{self.header.compression_level}, cde threads:{threads_str})')
            info_list_append('')
            info_list_append(f'scanned path    : {self_header.scan_path}')
            info_list_med_append(f'scanned path    : {self_header.scan_path}')
            info_list_append(f'scanned space   : {bytes_to_str(self_header.sum_size)}')
            info_list_med_append(f'scanned space   : {bytes_to_str(self_header.sum_size)}')
            info_list_append(f'scanned files   : {fnumber(self_header.quant_files)}')
            info_list_med_append(f'scanned files   : {fnumber(self_header.quant_files)}')
            info_list_append(f'scanned folders : {fnumber(self_header.quant_folders)}')
            info_list_med_append(f'scanned folders : {fnumber(self_header.quant_folders)}')
            info_list_append(f'version         : {self_header.data_format_version}')
            info_list_med_append(f'version         : {self_header.data_format_version}')

            try:
                info_list_append(f'free space      : {bytes_to_str(self_header.free)}')
                info_list_med_append(f'free space      : {bytes_to_str(self_header.free)}')
            except:
                info_list_append(f'free space      : unknown')
                info_list_med_append(f'free space      : unknown')

            info_list_med_append(f'custom data     : {bytes_to_str(self_header.cde_size_extracted)}')

            self.txtinfo_medium = '\n'.join(info_list_med)

            if hasattr(self_header, 'info'):
                info_list_append('')
                info_list_append(self_header.info)

            scanning_time_str = f'{str(round(self_header.scanning_time,2))}'

            cde_stats_time_all_str = ''
            if self_header.cde_stats_time_all:
                cde_stats_time_all_str = f'{str(round(self_header.cde_stats_time_all,2))}'

            customdata_time = self.header.compression_time['customdata']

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

            info_list_append('')
            info_list_append('----------------+------------------------------------------------------------------------------------------------')
            info_list_append('Internals       |  compressed  serialized    original       items  references   read time  compr.time  CDE errors')
            info_list_append('----------------+------------------------------------------------------------------------------------------------')

            h_data = self_header.zipinfo["header"]
            cd_data = self_header.zipinfo["customdata"]

            info_list_append(f'Header          |{bytes_to_str_mod(h_data[0]).rjust(12)          }{bytes_to_str_mod(h_data[1]).rjust(12)     }{bytes_to_str_mod(h_data[2]).rjust(12)    }')

            if self_header.data_format_version == DATA_FORMAT_VERSION:
                info_list_append(f'Scan time       |{"".rjust(12)}{"".rjust(12)}{"".rjust(12)}{"".rjust(12)}{"".rjust(12)}{scanning_time_str.rjust(11)}s')

                fs_items_count=max(1,self_header.references_names+1)
                for component_name in record_data_fields:
                    component_data=self_header.zipinfo.get(component_name,(0,0,0))
                    component_time=self_header.compression_time.get(component_name,0)
                    component_references=''
                    if component_name=='fs_names':
                        component_references=fnumber(self_header.references_names)
                    elif component_name=='fs_cd_nrs':
                        component_references=fnumber(self_header.references_cd)

                    info_list_append(
                        f'{component_name:<16}|'
                        f'{bytes_to_str_mod(component_data[0]).rjust(12)}'
                        f'{bytes_to_str_mod(component_data[1]).rjust(12)}'
                        f'{bytes_to_str_mod(component_data[2]).rjust(12)}'
                        f'{fnumber(fs_items_count).rjust(12)}'
                        f'{component_references.rjust(12)}'
                        f'{"".rjust(12)}'
                        f'{str(round(component_time,2)).rjust(11)}s'
                    )
            else:
                fs_data = self_header.zipinfo["filestructure"]
                fn_data = self_header.zipinfo["filenames"]
                filestructure_time = self_header.compression_time['filestructure']
                filenames_time = self_header.compression_time['filenames']
                info_list_append(f'Filestructure   |{bytes_to_str_mod(fs_data[0]).rjust(12)         }{bytes_to_str_mod(fs_data[1]).rjust(12)    }{bytes_to_str_mod(fs_data[2]).rjust(12)   }{"".rjust(12)}{"".rjust(12)}{scanning_time_str.rjust(11)}s{str(round(filestructure_time,2)).rjust(11)}s')
                info_list_append(f'File Names      |{bytes_to_str_mod(fn_data[0]).rjust(12)         }{bytes_to_str_mod(fn_data[1]).rjust(12)    }{bytes_to_str_mod(fn_data[2]).rjust(12)   }{fnumber(self_header.items_names).rjust(12)    }{fnumber(self_header.references_names).rjust(12)}{"".rjust(12)}{str(round(filenames_time,2)).rjust(11)}s')

            if cd_data[0]:
                info_list_append(f'Custom Data     |{bytes_to_str_mod(cd_data[0]).rjust(12)     }{bytes_to_str_mod(cd_data[1]).rjust(12)     }{bytes_to_str_mod(cd_data[2]).rjust(12)  }{fnumber(self_header.items_cd).rjust(12)       }{fnumber(self_header.references_cd).rjust(12)}{cde_stats_time_all_str.rjust(11)}s{str(round(customdata_time,2)).rjust(11)}s{fnumber(cde_errors).rjust(12)}')

            try:
                if self_header.cde_list:
                    info_list_append('----------------+------------------------------------------------------------------------------------------------')
                    for nr,(expressions,use_smin,smin_int,use_smax,smax_int,executable,parameters,shell,timeout,crc) in enumerate(self_header.cde_list):
                        info_list_append(f'rule nr {str(nr).rjust(2)}      |                        {bytes_to_str(self_header.cde_stats_size[nr]).rjust(12)}{fnumber(self_header.cde_stats_uniq[nr]).rjust(12)}{fnumber(self_header.cde_stats_refs[nr]).rjust(12)}{str(round(self_header.cde_stats_time[nr],2)).rjust(11)}s{"".rjust(12)}{fnumber(self_header.files_cde_errors_quant[nr]).rjust(12)}')
                    info_list_append('----------------+------------------------------------------------------------------------------------------------')
            except Exception as EE:
                info_list_append(str(EE))
                #print('record:',file_name,' error:',str(EE))

            try:
                if self_header.cde_list:
                    info_list_append('')
                    info_list_append('Custom Data Extractors and rules:')
                    for nr,(expressions,use_smin,smin_int,use_smax,smax_int,executable,parameters,shell,timeout,crc) in enumerate(self_header.cde_list):
                        info_list_append(f'\nrule nr    : {nr}')

                        if expressions:
                            expressions_expanded = ','.join(list(expressions))
                            info_list_append(f'files      : {expressions_expanded}')

                        if use_smin:
                            info_list_append(f'min size   : {bytes_to_str(smin_int)}')
                        if use_smax:
                            info_list_append(f'max size   : {bytes_to_str(smax_int)}')

                        in_shell_string = '(in shell)' if shell else ''
                        info_list_append(f'command    : {executable} {parameters} {in_shell_string}')
                        if timeout:
                            info_list_append(f'timeout    : {timeout}s')
            except Exception as EE:
                print('record:',file_name,' error:',str(EE))

            loaded_fs_info = 'filesystem  - ' + ('loaded' if self.decompressed_filestructure else 'not loaded yet')
            loaded_cd_info = 'custom data - ' + ('not present' if not bool(cd_data[0]) else 'loaded' if self.decompressed_customdata else 'not loaded yet')

            info_list_append('')
            info_list_append(loaded_fs_info)
            info_list_append(loaded_cd_info)

            info_list_append('')
            info_list_append('history:')
            for hist_entry in self_header.history_stack:
                line_list = []

                try:
                    hist_code = hist_entry[0]
                    hist_time = hist_entry[1]

                    line_list.extend( [hist_code_2_str[hist_code],strftime('%Y/%m/%d %H:%M:%S',localtime_catched(hist_time))] )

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

            try:
                sublist=[]
                for ext,ext_stat in sorted(self.header.ext_stats.items(),key = lambda x : x[1],reverse=True):
                    sublist.append(f'{bytes_to_str(self.header.ext_stats_size[ext]).rjust(12)}  {fnumber(ext_stat).rjust(12)}      {ext}')
                info_list_append('')
                info_list_append('Files extensions statistics by quantity:')
                info_list_append('========================================')
                info_list.extend(sublist)

                sublist_size=[]
                for ext,ext_stat in sorted(self.header.ext_stats_size.items(),key = lambda x : x[1],reverse=True):
                    sublist_size.append(f'{bytes_to_str(self.header.ext_stats_size[ext]).rjust(12)}   {fnumber(self.header.ext_stats[ext]).rjust(12)}      {ext}')
                info_list_append('')
                info_list_append('Files extensions statistics by space:')
                info_list_append('========================================')
                info_list.extend(sublist_size)
            except Exception as se:
                pass
                #print('record:',file_name,' error:',str(se))

        self.txtinfo = '\n'.join(info_list)

    def has_cd(self):
        return bool(self.header.zipinfo["customdata"][0])

    decompressed_filestructure = False
    def decompress_filestructure(self):
        if not self.decompressed_filestructure:
            try:
                with ZipFile(self.file_path, "r") as zip_file:
                    zip_file_read = zip_file.read
                    decompressor = ZstdDecompressor()
                    decompressor_decompress = decompressor.decompress

                    if self.header.data_format_version == DATA_FORMAT_VERSION:
                        for component_name in record_data_fields:
                            setattr(self,component_name,unpackb( decompressor_decompress(zip_file_read(component_name)),strict_map_key=False ) )

                    else:
                        filestructure = loads( decompressor_decompress(zip_file_read('filestructure')) )
                        filenames = loads( decompressor_decompress(zip_file_read('filenames')) )

                        self.filestructure_old2new(filestructure,filenames)

                    self.parents2children_conv()

                    del decompressor

                self.decompressed_filestructure = True
                self.prepare_info()

                return True
            except Exception as df_exc:
                print(f'file:{self.file_path}, ERROR:{df_exc}')
                return False

        return False

    def unload_filestructure(self):
        self.decompressed_filestructure = False
        del self.filestructure
        gc_collect()
        self.filestructure = ()
        self.prepare_info()

    decompressed_customdata = False
    def decompress_customdata(self):
        if not self.decompressed_customdata:
            with ZipFile(self.file_path, "r") as zip_file:
                decompressor = ZstdDecompressor()

                if self.header.data_format_version == DATA_FORMAT_VERSION:
                    try:
                        self.customdata = unpackb( decompressor.decompress( zip_file.read('customdata') ),strict_map_key=False )
                    except:
                        self.customdata = []
                else:
                    try:
                        self.customdata = loads( decompressor.decompress( zip_file.read('customdata') ) )
                    except:
                        self.customdata = []

                del decompressor
                gc_collect()

            self.decompressed_customdata = True
            self.prepare_info()

            return True

        return False

    def unload_customdata(self):
        self.decompressed_customdata = False
        del self.customdata
        gc_collect()
        self.customdata = []
        self.prepare_info()

