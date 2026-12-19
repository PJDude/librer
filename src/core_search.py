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

"""Record creation and multi-record search workflows."""

from shutil import rmtree
from tempfile import mkdtemp
from threading import Lock,Thread

from core_base import *


class LibrerCoreSearchMixin:
    def create_new_record(self,temp_dir,update_callback,new_label,group=None):
        self.log.info('create_new_record')
        self_log_info = self.log.info

        new_file_path=path_join(
            self.db_dir,
            make_record_filename(new_label,'scan',self.db_dir),
        )

        command = list(self.record_exe)
        command.append('create')
        command.append(new_file_path)
        command.append(temp_dir)

        self.abort_action=False
        self.abort_action_single=False

        self.stdout_sum_size = 0
        self.stdout_quant_files = 0
        self.stdout_quant_folders = 0
        self.stdout_info_line_current = ''
        self.stdout_compression_component = ''
        self.stdout_compression_total_bytes = 0
        self.stdout_cde_size = 0

        self.stage = 0

        self.stdout_cde_size_extracted=0
        self.stdout_cde_errors_quant_all=0
        self.stdout_files_cde_quant=0
        self.stdout_files_cde_quant_sum=0
        self.stdout_files_cde_size=0
        self.stdout_files_cde_size_sum=0
        self.stdout_cde_complete=False

        def threaded_run(command,info_semi_list,processes_semi_list):
            command_str = ' '.join(command)

            try:
                subprocess = uni_popen(command,stdin=PIPE)
            except Exception as re:
                print('create_new_record threaded_run run error',re)
                info_semi_list[0]=f'create_new_record threaded_run run error: {re}'
                sys.exit() #thread

            processes_semi_list[0]=subprocess
            subprocess_stdout_readline = subprocess.stdout.readline
            #subprocess_stderr_readline = subprocess.stderr.readline
            subprocess_poll = subprocess.poll

            while subprocess_poll() is None:
                #if line_err := subprocess_stderr_readline():
                #    print("create_new_record error:",line_err)

                if line := subprocess_stdout_readline():
                    line_strip = line.strip()

                    if not line_strip:
                        continue

                    self_log_info(f'rec:{line_strip}')
                    try:
                        if line_strip[0]!='#':
                            val = json_loads(line_strip)

                            if isinstance(val,dict):
                                kind=val.get('type')
                                if kind=='stage':
                                    stage=val.get('stage')
                                    if isinstance(stage,int):
                                        self.stage=stage
                                    else:
                                        self_log_info(f'ERROR INVALID STAGE MESSAGE:{val!r}')
                                elif kind=='compression':
                                    phase=val.get('phase')
                                    component=val.get('component')
                                    if not isinstance(component,str):
                                        self_log_info(f'ERROR INVALID COMPRESSION MESSAGE:{val!r}')
                                        continue
                                    self.stage=4
                                    if phase=='serializing':
                                        self.stdout_info_line_current=f'Serializing {component} ...'
                                    elif phase=='compressing':
                                        current_bytes=val.get('current_bytes')
                                        total_bytes=val.get('total_bytes')
                                        percent=val.get('percent')
                                        if not isinstance(current_bytes,(int,float)) or not isinstance(total_bytes,(int,float)) or not isinstance(percent,(int,float)):
                                            self_log_info(f'ERROR INVALID COMPRESSION PROGRESS:{val!r}')
                                            continue
                                        current_bytes=int(current_bytes)
                                        total_bytes=int(total_bytes)
                                        percent=float(percent)
                                        self.stdout_info_line_current=(
                                            f'Compressing {component}\n'
                                            f'{bytes_to_str(current_bytes)} / {bytes_to_str(total_bytes)} ({percent:.2f}%)'
                                        )
                                    else:
                                        self_log_info(f'ERROR UNKNOWN COMPRESSION PHASE:{val!r}')
                                else:
                                    self_log_info(f'ERROR UNRECOGNIZED MESSAGE:{val!r}')
                                continue

                            if not isinstance(val,list) or not val:
                                self_log_info(f'ERROR INVALID SUBPROCESS MESSAGE:{val!r}')
                                continue

                            kind = val[0]

                            if kind == 'stage':
                                self.stage = val[1]
                            elif kind == 'compression':
                                if len(val)<3 or not isinstance(val[2],str):
                                    self_log_info(f'ERROR INVALID COMPRESSION MESSAGE:{val!r}')
                                    continue
                                phase,component=val[1:3]
                                self.stage=4
                                if phase=='serializing':
                                    self.stdout_compression_component=component
                                    self.stdout_compression_total_bytes=0
                                    self.stdout_info_line_current=f'Serializing {component} ...'
                                elif phase=='start':
                                    if len(val) not in (4,5) or not isinstance(val[3],(int,float)) or (len(val)==5 and not isinstance(val[4],(int,float))):
                                        self_log_info(f'ERROR INVALID COMPRESSION START:{val!r}')
                                        continue
                                    self.stdout_compression_component=component
                                    self.stdout_compression_total_bytes=int(val[3])
                                    total_bytes=self.stdout_compression_total_bytes
                                    current_bytes=int(val[4]) if len(val)==5 else 0
                                    percent=(current_bytes*100/total_bytes) if total_bytes else 0
                                    self.stdout_info_line_current=(
                                        f'Compressing {component}\n'
                                        f'{bytes_to_str(current_bytes)} / {bytes_to_str(total_bytes)} ({percent:.2f}%)'
                                    )
                                elif phase=='progress':
                                    if len(val)!=5 or component!=self.stdout_compression_component:
                                        self_log_info(f'ERROR INVALID COMPRESSION PROGRESS:{val!r}')
                                        continue
                                    current_bytes,percent=val[3:5]
                                    if not isinstance(current_bytes,(int,float)) or not isinstance(percent,(int,float)):
                                        self_log_info(f'ERROR INVALID COMPRESSION PROGRESS:{val!r}')
                                        continue
                                    current_bytes=int(current_bytes)
                                    percent=float(percent)
                                    total_bytes=self.stdout_compression_total_bytes
                                    self.stdout_info_line_current=(
                                        f'Compressing {component}\n'
                                        f'{bytes_to_str(current_bytes)} / {bytes_to_str(total_bytes)} ({percent:.2f}%)'
                                    )
                                elif phase=='compressing' and len(val)==6:
                                    current_bytes,total_bytes,percent=val[3:6]
                                    if not all(isinstance(value,(int,float)) for value in (current_bytes,total_bytes,percent)):
                                        self_log_info(f'ERROR INVALID COMPRESSION PROGRESS:{val!r}')
                                        continue
                                    self.stdout_compression_component=component
                                    self.stdout_compression_total_bytes=int(total_bytes)
                                    self.stdout_info_line_current=(
                                        f'Compressing {component}\n'
                                        f'{bytes_to_str(int(current_bytes))} / {bytes_to_str(int(total_bytes))} ({float(percent):.2f}%)'
                                    )
                                else:
                                    self_log_info(f'ERROR UNKNOWN COMPRESSION PHASE:{val!r}')
                            elif kind == 'error':
                                self.stdout_info_line_current = val[1]
                            elif kind == 'info':
                                self.stdout_info_line_current = val[1]
                            elif kind == 'scan-line':
                                self.stdout_info_line_current = val[1]
                            else:
                                if self.stage==0: #scan
                                    self.stdout_sum_size,self.stdout_quant_files,self.stdout_quant_folders,self.stdout_info_line_current = val[1:5]

                                elif self.stage==1: #cde
                                    if val[0]=='cdeinit':
                                        #files_cde_quant_sum,files_cde_size_sum
                                        self.stdout_files_cde_quant_sum = val[1]
                                        self.stdout_files_cde_size_sum = val[2]
                                        self.stdout_cde_complete=False
                                    elif val[0]=='cde':
                                        self.stdout_info_line_current = val[1]
                                        self.stdout_cde_size = val[2]

                                        self.stdout_cde_size_extracted=val[3]
                                        self.stdout_cde_errors_quant_all=val[4]
                                        self.stdout_files_cde_quant=val[5]
                                        self.stdout_files_cde_size=val[6]
                                    elif val[0]=='cde-done':
                                        if len(val)!=5:
                                            self_log_info(f'ERROR INVALID CDE COMPLETION MESSAGE:{val!r}')
                                            continue
                                        self.stdout_cde_size_extracted=val[1]
                                        self.stdout_cde_errors_quant_all=val[2]
                                        self.stdout_files_cde_quant=val[3]
                                        self.stdout_files_cde_size=val[4]
                                        self.stdout_cde_complete=True
                                    else:
                                        self_log_info('ERROR UNRECOGNIZED LINE')

                                elif self.stage==2: #pack
                                    self.stdout_info_line_current = val[1]

                                elif self.stage==3: #save
                                    self.stdout_info_line_current = val[1]

                                elif self.stage==5: #end
                                    pass
                        else:
                            #if line_strip:
                            #    self_log_info(f'rec#:{line_strip}')
                            info_semi_list[0]=line_strip
                    except ValueError:
                        self_log_info(f'rec non-JSON output: {line_strip}')
                    except Exception as e:
                        info_semi_list[0]=f'threaded_run work error create_new_record:\'{e}\' line:{line_strip}'
                        self_log_info(f'threaded_run work error create_new_record:\'{e}\' line:{line_strip}')
                else:
                    sleep(0.001)

            subprocess.stdout.close()
            subprocess.wait()

            sys.exit() #thread

        info_semi_list=[None]
        processes_semi_list=[None]
        job = Thread(target=lambda : threaded_run(command,info_semi_list,processes_semi_list),daemon=True)
        job.start()
        job_is_alive = job.is_alive
        abort_started_at=None
        abort_forced=False

        ###########################################
        while job_is_alive():
            subprocess=processes_semi_list[0]
            if subprocess:
                if self.abort_action:
                    send_signal(subprocess,temp_dir,0)
                    abort_started_at=perf_counter()
                    self.abort_action=False
                if self.abort_action_single:
                    send_signal(subprocess,temp_dir,1)
                    self.abort_action_single=False
                if (
                    abort_started_at is not None
                    and perf_counter()-abort_started_at>=5
                    and subprocess.poll() is None
                ):
                    self_log_info('compression abort did not finish in time; stopping record subprocess')
                    kill_subprocess(subprocess,lambda message,force=None:self_log_info(message))
                    abort_forced=True
                    abort_started_at=None
            sleep(0.1)

        job.join()
        ###########################################

        if info_semi_list[0]:
            self_log_info(info_semi_list[0])

        if abort_forced:
            try:
                os_remove(new_file_path)
            except OSError:
                pass
            return

        if not path_exists(new_file_path):
            self_log_info(f'new record was not written: {new_file_path}')
            return

        #nie wiadomo czy przerwano na skanie czy cde
        new_record = self.create()

        if res:=new_record.load(new_file_path) :
            self.log.warning(f'removing (0):{new_file_path=}')
            self.records.remove(new_record)
            self_log_info(res)
        else:
            if group:
                self.assign_new_group(new_record,group)

            self._cache_record_header(new_record)
            update_callback(new_record)

        return True

    def search_items_in_records(self,
            temp_dir,
            #range_par,
            records_to_process_par,
            size_min,size_max,
            t_min,t_max,
            search_filename_search_kind,name_expr,name_case_sens,
            search_cd_search_kind,cd_expr,cd_case_sens,
            filename_fuzzy_threshold,cd_fuzzy_threshold,
            type_folders,type_files,max_subprocesses=None):

        self.total_search_progress = 0

        self.log.info(f'search_items_in_records:{size_min},{size_max},{search_filename_search_kind},{name_expr},{name_case_sens},{search_cd_search_kind},{cd_expr},{cd_case_sens},{filename_fuzzy_threshold},{cd_fuzzy_threshold},{type_folders},{type_files}')

        self.search_results_clean()
        def record_file_size(record):
            size=getattr(record.header,'record_size',-1)
            return size if type(size) is int and size>=0 else 0

        records_to_process = sorted(
            records_to_process_par,
            reverse=True,
            key=record_file_size,
        )
        params = {"size_min":size_min,"size_max":size_max,
            "t_min":t_min,"t_max":t_max,
            "search_filename_search_kind":search_filename_search_kind,"name_expr":name_expr,"name_case_sens":name_case_sens,
            "search_cd_search_kind":search_cd_search_kind,"cd_expr":cd_expr,"cd_case_sens":cd_case_sens,
            "filename_fuzzy_threshold":filename_fuzzy_threshold,"cd_fuzzy_threshold":cd_fuzzy_threshold,"type_folders":type_folders,"type_files":type_files}
        self.search_res_quant=0
        self.search_record_nr=0
        self.abort_action = False
        for record in records_to_process:
            record.abort_action = False
            record.search_results_clean()

        records_to_process_len=len(records_to_process)
        self.records_perc_info=0
        self.search_errors=[]
        self.info_line='Initializing search subprocesses ...'
        if not records_to_process:
            return True

        try:
            max_processes=max(
                1,int(max_subprocesses if max_subprocesses is not None else (cpu_count() or 1))
            )
        except (TypeError,ValueError) as error:
            self.search_errors=[f'invalid maximum subprocess count: {error}']
            self.info_line=self.search_errors[0]
            self.log.error(self.info_line)
            return False
        worker_count=min(max_processes,records_to_process_len)

        shards=[[] for _ in range(worker_count)]
        shard_file_sizes=[0]*worker_count
        expected_progress={}
        records_by_path={}
        for record in records_to_process:
            record_path=abspath(record.file_path)
            records_by_path[record_path]=record
            expected=record.header.quant_files+record.header.quant_folders
            expected_progress[record_path]=max(0,int(expected))
            shard_index=min(range(worker_count),key=shard_file_sizes.__getitem__)
            shards[shard_index].append(record_path)
            shard_file_sizes[shard_index]+=record_file_size(record)

        search_params=dict(params)
        result_sets={record_path:set() for record_path in records_by_path}
        result_set_add_by_path={
            record_path:results.add
            for record_path,results in result_sets.items()
        }
        progress_by_record={record_path:0 for record_path in records_by_path}
        search_results_append_by_path={
            record_path:record.search_results.append
            for record_path,record in records_by_path.items()
        }
        completed_records=set()
        completed_records_add=completed_records.add
        errors_by_record={}
        errors_by_record_setdefault=errors_by_record.setdefault
        errors=[]
        errors_append=errors.append
        lock=Lock()
        workers=[]

        def cleanup_comm_dir(comm_dir):
            try:
                rmtree(comm_dir)
            except FileNotFoundError:
                pass
            except OSError as cleanup_error:
                self.log.warning(
                    'could not remove search communication directory %s: %s',
                    comm_dir,cleanup_error,
                )

        def update_progress_locked():
            self.total_search_progress=sum(progress_by_record.values())
            self.search_res_quant=sum(len(results) for results in result_sets.values())
            self.search_record_nr=len(completed_records)
            self.records_perc_info=(
                len(completed_records)*100.0/records_to_process_len
            )

        def add_error(message):
            with lock:
                errors_append(str(message))
                self.search_errors=list(errors)
                self.info_line=f'Search errors: {len(errors)}'
            self.log.error('search_items_in_records: %s',message)

        def handle_event(event,assigned_paths):
            if not isinstance(event,dict):
                raise ValueError(f'invalid search event: {event!r}')
            event_get=event.get
            if event_get('protocol')!=1:
                raise ValueError(f'invalid search event: {event!r}')
            event_type=event_get('type')
            if event_type in ('error','done'):
                if event_type=='error':
                    add_error(event_get('message','record subprocess error'))
                elif not event_get('success') and not event_get('aborted'):
                    if not any(path in errors_by_record for path in assigned_paths):
                        add_error(f'search subprocess reported failure for {assigned_paths!r}')
                return

            record_value=event_get('record')
            if not isinstance(record_value,str):
                raise ValueError(f'{event_type} event has no record path')
            record_path=abspath(record_value)
            if record_path not in assigned_paths or record_path not in records_by_path:
                raise ValueError(f'event references unassigned record: {record_value!r}')

            if event_type=='record-start':
                return
            if event_type=='progress':
                current=event_get('current')
                if isinstance(current,bool) or not isinstance(current,int) or current<0:
                    raise ValueError(f'invalid progress value for {record_value!r}')
                expected=expected_progress[record_path]
                with lock:
                    progress_by_record[record_path]=min(current,expected)
                    update_progress_locked()
                return
            if event_type=='result':
                index=event_get('index')
                size=event_get('size')
                mtime=event_get('mtime')
                path_tuple=event_get('path')
                if (
                    isinstance(index,bool) or not isinstance(index,int)
                    or isinstance(size,bool) or not isinstance(size,int)
                    or isinstance(mtime,bool) or not isinstance(mtime,int)
                    or not isinstance(path_tuple,list)
                    or any(not isinstance(part,str) for part in path_tuple)
                ):
                    raise ValueError(f'invalid result event for {record_value!r}')
                result=(tuple(path_tuple),size,mtime,index)
                with lock:
                    if result not in result_sets[record_path]:
                        result_set_add_by_path[record_path](result)
                        search_results_append_by_path[record_path](result)
                    update_progress_locked()
                return
            if event_type=='record-error':
                message=event_get('message','record search failed')
                errors_by_record_setdefault(record_path,[]).append(str(message))
                add_error(f'{record_value}: {message}')
                return
            if event_type=='record-done':
                with lock:
                    completed_records_add(record_path)
                    expected=expected_progress[record_path]
                    if event_get('success') and not event_get('aborted'):
                        progress_by_record[record_path]=expected
                    if (
                        not event_get('success')
                        and not event_get('aborted')
                        and record_path not in errors_by_record
                    ):
                        message=event_get('message') or 'record search did not complete'
                        errors_by_record_setdefault(record_path,[]).append(str(message))
                        errors_append(f'{record_value}: {message}')
                        self.search_errors=list(errors)
                    update_progress_locked()
                return
            raise ValueError(f'unknown search event type: {event_type!r}')

        try:
            for shard in shards:
                comm_dir=mkdtemp(prefix='librer-search-',dir=temp_dir)
                worker={
                    'comm_dir':comm_dir,
                    'records':shard,
                    'process':None,
                    'signal_sent':False,
                    'thread':None,
                }
                workers.append(worker)
                search_info_path=path_join(comm_dir,SEARCH_DAT_FILE)
                with open(search_info_path,'w',encoding='utf-8') as search_file:
                    search_file.write(json_dumps({**search_params,'records':shard}))
        except Exception as setup_error:
            for worker in workers:
                    cleanup_comm_dir(worker['comm_dir'])
            message=f'could not prepare search subprocesses: {setup_error}'
            self.search_errors=[message]
            self.info_line=message
            self.log.exception(message)
            return False

        def run_worker(worker):
            assigned_paths=set(worker['records'])
            process=None
            worker_done=False
            try:
                command=list(self.record_exe)
                command.extend(['search-batch',worker['comm_dir']])
                self.log.info('starting search subprocess: %s',command)
                process=uni_popen(command)
                with lock:
                    worker['process']=process
                stdout=process.stdout
                if stdout is None:
                    raise RuntimeError('search subprocess stdout is unavailable')

                for line in stdout:
                    if not line:
                        continue
                    if line.startswith('#'):
                        self.log.info('search subprocess: %s',line.rstrip())
                        continue
                    try:
                        event=json_loads(line)
                        if event.get('type')=='done':
                            worker_done=True
                        handle_event(event,assigned_paths)
                    except Exception as event_error:
                        add_error(
                            f'malformed search output from {worker["records"]!r}: '
                            f'{event_error}; line={line.rstrip()!r}'
                        )

                stdout.close()
                return_code=process.wait()
                if return_code!=0:
                    add_error(
                        f'search subprocess exited with status {return_code} '
                        f'for {worker["records"]!r}'
                    )
                if not worker_done:
                    add_error(f'search subprocess ended without a done event: {worker["records"]!r}')
                for record_path in worker['records']:
                    if record_path not in completed_records:
                        message='search subprocess ended before record completion'
                        with lock:
                            completed_records_add(record_path)
                            if record_path not in errors_by_record:
                                errors_by_record_setdefault(record_path,[]).append(message)
                                errors_append(f'{record_path}: {message}')
                                self.search_errors=list(errors)
                            update_progress_locked()
            except Exception as worker_error:
                add_error(f'search worker failed for {worker["records"]!r}: {worker_error}')
                for record_path in worker['records']:
                    with lock:
                        completed_records_add(record_path)
                        errors_by_record_setdefault(record_path,[]).append(str(worker_error))
                        update_progress_locked()
            finally:
                if process is not None:
                    try:
                        if process.stdout and not process.stdout.closed:
                            process.stdout.close()
                    except Exception as close_error:
                        self.log.warning(
                            'could not close search subprocess stdout: %s',close_error,
                        )
                    if process.poll() is None:
                        try:
                            process.wait(timeout=1)
                        except Exception as wait_error:
                            self.log.warning(
                                'search subprocess did not stop after stdout closed: %s',
                                wait_error,
                            )
                            process.kill()
                            process.wait()

        try:
            self.info_line=f'Searching with {worker_count} subprocesses ...'
            for worker in workers:
                worker['thread']=Thread(target=run_worker,args=(worker,),daemon=True)
                try:
                    worker['thread'].start()
                except Exception as start_error:
                    message=f'could not start search worker: {start_error}'
                    add_error(message)
                    with lock:
                        for record_path in worker['records']:
                            completed_records_add(record_path)
                            errors_by_record_setdefault(record_path,[]).append(message)
                        update_progress_locked()

            while any(
                worker['thread'] is not None and worker['thread'].is_alive()
                for worker in workers
            ):
                if self.abort_action:
                    self.info_line='Aborting search ...'
                    for worker in workers:
                        process=worker['process']
                        if process is not None and not worker['signal_sent']:
                            if not send_signal(process,worker['comm_dir']):
                                add_error(
                                    f'could not signal search subprocess for {worker["records"]!r}'
                                )
                            worker['signal_sent']=True
                with lock:
                    update_progress_locked()
                sleep(0.05)

            for worker in workers:
                worker['thread'].join()
        finally:
            for worker in workers:
                cleanup_comm_dir(worker['comm_dir'])

        self.search_errors=list(errors)
        if self.abort_action:
            self.info_line='Search aborted.'
        elif errors:
            self.info_line=f'Search completed with {len(errors)} error(s).'
        else:
            self.info_line='Search completed.'
        return True
