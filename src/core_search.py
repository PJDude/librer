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

    def find_items_in_records(self,
            temp_dir,
            #range_par,
            records_to_process_par,
            size_min,size_max,
            t_min,t_max,
            find_filename_search_kind,name_expr,name_case_sens,
            find_cd_search_kind,cd_expr,cd_case_sens,
            filename_fuzzy_threshold,cd_fuzzy_threshold,
            type_folders,type_files,max_subprocesses=None):

        self.total_search_progress = 0

        self.log.info(f'find_items_in_records:{size_min},{size_max},{find_filename_search_kind},{name_expr},{name_case_sens},{find_cd_search_kind},{cd_expr},{cd_case_sens},{filename_fuzzy_threshold},{cd_fuzzy_threshold},{type_folders},{type_files}')

        self.find_results_clean()

        #records_to_process = [range_par] if range_par else list(self.records)

        records_to_process = sorted(records_to_process_par,reverse = True,key = lambda x : x.header.quant_files)
        #print(f'{records_to_process=}')

        params = {"size_min":size_min,"size_max":size_max,
            "t_min":t_min,"t_max":t_max,
            "find_filename_search_kind":find_filename_search_kind,"name_expr":name_expr,"name_case_sens":name_case_sens,
            "find_cd_search_kind":find_cd_search_kind,"cd_expr":cd_expr,"cd_case_sens":cd_case_sens,
            "filename_fuzzy_threshold":filename_fuzzy_threshold,"cd_fuzzy_threshold":cd_fuzzy_threshold,"type_folders":type_folders,"type_files":type_files}

        searchinfofile = sep.join([temp_dir,SEARCH_DAT_FILE])
        print(f'writing file:{searchinfofile}')
        try:
            with open(searchinfofile, "w") as f:
                f.write(json_dumps(params))
        except Exception as e:
            print(e)

        record_command_list={}

        for record_nr,record in enumerate(records_to_process):
            curr_command_list = record_command_list[record_nr] = list(self.record_exe)
            curr_command_list.extend(['search',record.file_path,temp_dir])
            self.log.info(f'curr_command_list: {curr_command_list}')

        self.find_res_quant = 0

        self.search_record_nr=0

        self.abort_action = False
        for record in records_to_process:
            record.abort_action = False

        ############################################################

        max_processes = max(1,int(max_subprocesses if max_subprocesses is not None else (cpu_count() or 1)))

        records_to_process_len = len(records_to_process)

        #####################################################
        def threaded_run(record_nr,commands_list,results_list,progress_list,info_list,processes_list):
            find_results_temp_set=set()
            find_results_temp_set_add=find_results_temp_set.add
            #results_add = results_list[record_nr].find_results.add

            try:
                subprocess = uni_popen(commands_list[record_nr])
            except Exception as re:
                print('find_items_in_records threaded_run run error',re)
                info_list[record_nr].append(f'find_items_in_records threaded_run run error: {re}')
                sys.exit() #thread

            processes_list[record_nr]=subprocess
            subprocess_stdout_readline = subprocess.stdout.readline
            #subprocess_stderr_readline = subprocess.stderr.readline
            subprocess_poll = subprocess.poll

            while subprocess_poll() is None:
                #if line_err := subprocess_stderr_readline():
                #    print('ERROR SEARCH:',line_err)

                if line := subprocess_stdout_readline():
                    try:
                        if line[0]!='#':

                            val = json_loads(line.strip())

                            #index,size,mtime,self_index_to_path_tuple
                            progress_list[record_nr]=int(val[0])
                            if len(val)>1:
                                index,size,mtime,path_tuple = val[1:]

                                find_results_temp_set_add( (tuple(path_tuple),int(size),int(mtime),int(index)) )
                        else:
                            info_list[record_nr].append(line.strip())
                    except Exception as e:
                        print(f'threaded_run work error find_items_in_records:{e} line:{line}')
                        info_list[record_nr].append(f'threaded_run work error find_items_in_records:{e} line:{line}')
                else:
                    sleep(0.001)

                #if subprocess_poll() is not None:
                #    break

            subprocess.stdout.close()
            subprocess.wait()

            results_list[record_nr].find_results = list(find_results_temp_set)

            sys.exit() #thread

        #####################################################
        self.info_line = 'Initializing subprocesses ...'
        jobs = {}

        total_progress=[]
        total_progress_append=total_progress.append
        info_list=[]
        info_list_append=info_list.append
        processes_list=[]
        processes_list_append=processes_list.append

        for record_nr,record in enumerate(records_to_process):
            total_progress_append(0)
            info_list_append([])
            processes_list_append(None)

            jobs[record_nr] = [0,None]

            record.find_results_clean()

        self.info_line = 'subprocesses run.'

        ############################################################
        #jobs[0] CODES
        #0 - waiting
        #1 - started and alive
        #2 - started and !alive

        while True:
            if self.abort_action:
                self.info_line = 'Aborting ...'

                for record_nr,subprocess in enumerate(processes_list):
                    if subprocess:
                        try:
                            subprocess.kill()
                        except Exception as ke:
                            print('killing error:',ke)

                break

            waiting_list = [ record_nr for record_nr in range(records_to_process_len) if jobs[record_nr][0]==0 ]
            waiting = len(waiting_list)
            running = len([record_nr for record_nr in range(records_to_process_len) if jobs[record_nr][0]==1 and jobs[record_nr][1].is_alive() ])
            finished = self.search_record_nr = records_to_process_len-running-waiting

            self.records_perc_info = (self.search_record_nr+0.5) * 100.0 / records_to_process_len

            self.info_line = f'Threads: waiting:{waiting}, running:{running}, finished:{finished}'

            if waiting:
                if running<max_processes:
                    record_nr = waiting_list[0]
                    job = jobs[record_nr]
                    job[1] = Thread(
                        target=threaded_run,
                        args=(record_nr,record_command_list,records_to_process,total_progress,info_list,processes_list),
                        daemon=True,
                    )
                    job[1].start()
                    job[0] = 1
                    sleep(0.01)
                    continue

            self.total_search_progress = sum(total_progress)
            self.find_res_quant = sum([len(record.find_results) for record in records_to_process])

            if running==0 and waiting==0:
                break

            sleep(0.1)
        #####################################################
        #for record in records_to_process:
            #record.find_results_tuples_set = {result[0] for result in record.find_results}
            #record.find_results_tuples_set = set(record.find_results)

        for record_nr,info in enumerate(info_list):
            self.log.info(f'got info for record:{record_nr}')
            for info_line in info:
                self.log.info(info_line)
            self.log.info('')

        for subprocess_combo in jobs.values():
            if subprocess_combo[0]==1:
                subprocess_combo[1].join()

        return True
