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
from csv import reader as csv_reader
from binascii import b2a_hex
from os.path import getsize
from struct import calcsize,unpack
from time import perf_counter

class LibrerCoreImportDataMixin:
    def parse_vvv_file(self,pathcatname,progress_callback=None):
        rows=set()
        rows_add=rows.add
        file_size=getsize(pathcatname)
        progress_total=max(file_size*2,1)
        if progress_callback:
            progress_callback(0,progress_total)
        with open(pathcatname,'r',encoding='utf-8',newline='') as source_file:
            last_progress_time=[0]

            def source_lines():
                while line:=source_file.readline():
                    if progress_callback:
                        now=perf_counter()
                        if now-last_progress_time[0]>=0.1:
                            progress_callback(
                                min(source_file.tell(),file_size),
                                progress_total,
                            )
                            last_progress_time[0]=now
                    yield line

            for row in csv_reader(source_lines(),delimiter='|',quotechar='"'):
                if row:
                    rows_add(tuple(row))
        processed_paths={}
        processed_dates={}
        processed_sizes={}
        cache_miss=object()
        processed_paths_get=processed_paths.get
        processed_dates_get=processed_dates.get
        processed_sizes_get=processed_sizes.get

        def process_path(path):
            processed_path=processed_paths_get(path,cache_miss)
            if processed_path is cache_miss:
                processed_path=tuple(
                    path.replace('\\','/').strip('/').split('/')
                )
                processed_paths[path]=processed_path
            return processed_path

        def process_date(date):
            processed_date=processed_dates_get(date,cache_miss)
            if processed_date is cache_miss:
                try:
                    parsed_date=parse_datetime(date)
                    processed_date=(
                        int(mktime(parsed_date.timetuple())) if parsed_date else 0
                    )
                except (TypeError,ValueError,OverflowError):
                    processed_date=0
                processed_dates[date]=processed_date
            return processed_date

        def process_size(size):
            processed_size=processed_sizes_get(size,cache_miss)
            if processed_size is cache_miss:
                try:
                    processed_size=int(size)
                except (TypeError,ValueError,OverflowError):
                    processed_size=0
                processed_sizes[size]=processed_size
            return processed_size

        volumes=defaultdict(set)
        volumes_add_by_name={}
        volumes_add_by_name_get=volumes_add_by_name.get
        rows_count=len(rows)
        for processed_count,row in enumerate(rows,1):
            try:
                volume,path,name,size,_extension,mtime,description=row
            except ValueError:
                pass
            else:
                add_volume_entry=volumes_add_by_name_get(volume)
                if add_volume_entry is None:
                    add_volume_entry=volumes[volume].add
                    volumes_add_by_name[volume]=add_volume_entry
                add_volume_entry((
                    volume,
                    process_path(path),
                    name,
                    process_size(size),
                    process_date(mtime),
                    description,
                ))
            if progress_callback and rows_count:
                progress_callback(
                    file_size+(processed_count*file_size//rows_count),
                    progress_total,
                )
        if progress_callback:
            progress_callback(progress_total,progress_total)
        return volumes

    def parse_cathy_file(self,pathcatname,progress_callback=None):
        ul_modulus=1_000_000_000
        ul_magic_base=500_410_407
        max_version=8
        file_size=getsize(pathcatname)
        progress_step=max(64*1024,file_size//100)
        bytes_read=0
        last_reported=0

        def report_progress(amount=0,force=False):
            nonlocal bytes_read,last_reported
            bytes_read+=amount
            if progress_callback and (
                force or bytes_read-last_reported>=progress_step
            ):
                progress_callback(min(bytes_read,file_size),file_size)
                last_reported=bytes_read

        def readbuf(source,fmt):
            size=calcsize(fmt)
            data=source.read(size)
            if len(data)!=size:
                raise ValueError(f'unexpected end of Cathy file: {pathcatname}')
            report_progress(len(data))
            return unpack(fmt,data)[0]

        def readstring(source):
            chunks=[]
            chunks_append=chunks.append
            while True:
                char=source.read(1)
                if not char:
                    raise ValueError(f'unexpected end of Cathy string: {pathcatname}')
                report_progress(1)
                if char==b'\x00':
                    return b''.join(chunks).decode('latin1')
                chunks_append(char)

        self.log.info('caf_import:%s',pathcatname)
        if progress_callback:
            progress_callback(0,file_size)
        with open(pathcatname,'rb') as source:
            magic=readbuf(source,'<L')
            if magic<=0 or magic%ul_modulus!=ul_magic_base:
                raise ValueError(f'incorrect Cathy magic number: {pathcatname}')
            version=magic//ul_modulus
            if version>2:
                version=readbuf(source,'h')
            if version>max_version:
                raise ValueError(f'incompatible Cathy version {version}: {pathcatname}')

            created=readbuf(source,'<L')
            device=readstring(source) if version>=2 else ''
            volume=readstring(source)
            alias=readstring(source)
            serial_bytes=source.read(4)
            if len(serial_bytes)!=4:
                raise ValueError(f'unexpected end of Cathy serial number: {pathcatname}')
            report_progress(len(serial_bytes))
            serial_hex=b2a_hex(serial_bytes).decode().upper()
            serial=''
            while serial_hex:
                serial+=serial_hex[-2:]
                serial_hex=serial_hex[:-2]
            serial_number=f'{serial[:4]}-{serial[4:]}'
            comment=readstring(source) if version>=4 else ''
            free_size=readbuf(source,'<f') if version>=1 else -1
            archive=readbuf(source,'h') if version>=6 else 0
            if archive==-1:
                archive=0

            folder_count=readbuf(source,'<l')
            for folder_index in range(folder_count):
                if folder_index==0 or version<=3:
                    readstring(source)
                if version>=3:
                    readbuf(source,'<l')
                    readbuf(source,'<d')

            entries=defaultdict(set)
            file_count=readbuf(source,'<l')
            for _ in range(file_count):
                date=readbuf(source,'<L')
                if version<=6:
                    length=readbuf(source,'<l')
                    path_id=readbuf(source,'H')
                elif version==7:
                    length=readbuf(source,'<q')
                    path_id=readbuf(source,'H')
                else:
                    length=readbuf(source,'<q')
                    path_id=readbuf(source,'<L')
                name=readstring(source)
                entries[path_id].add((date,length,name))

        report_progress(force=True)
        return (
            version,created,device,volume,alias,serial_number,comment,
            free_size,archive,entries,
        )

    def build_imported_fs(self,record,entries,results_queue_put=None):
        nodes={():0}
        record.fs_names=['']
        record.fs_sizes=[0]
        record.fs_times=[0]
        record.fs_parents=[-1]
        record.fs_codes=[LUT_encode[(True,False,False,False,False,True,False,False,False,False)]]
        record.cd_indexes={}
        record.scan_cd_info={}
        record._scan_packed=False
        fs_names=record.fs_names
        fs_sizes=record.fs_sizes
        fs_times=record.fs_times
        fs_parents=record.fs_parents
        fs_codes=record.fs_codes
        scan_cd_info=record.scan_cd_info
        customdata=record.customdata
        lut_encode=LUT_encode
        lut_decode=LUT_decode
        file_count=0
        folder_count=0
        total_size=0
        explicit_nodes=set()
        fs_names_append=fs_names.append
        fs_sizes_append=fs_sizes.append
        fs_times_append=fs_times.append
        fs_parents_append=fs_parents.append
        fs_codes_append=fs_codes.append
        explicit_nodes_add=explicit_nodes.add

        for path,size,is_dir,is_file,is_symlink,is_bind,mtime,cd_index,cd_ok in entries:
            path=tuple(component for component in path if component not in ('',None))
            if not path:
                continue
            parent_path=()
            for depth,name in enumerate(path):
                node_path=parent_path+(name,)
                node_index=nodes.get(node_path)
                if node_index is None:
                    node_index=len(fs_names)
                    nodes[node_path]=node_index
                    fs_names_append(name)
                    fs_sizes_append(0)
                    fs_times_append(0)
                    fs_parents_append(nodes[parent_path])
                    fs_codes_append(lut_encode[(True,False,False,False,False,False,False,False,False,False)])
                if depth==len(path)-1:
                    size=int(size or 0)
                    fs_sizes[node_index]=size
                    fs_times[node_index]=int(mtime or 0)
                    fs_codes[node_index]=lut_encode[(bool(is_dir),bool(is_file),bool(is_symlink),bool(is_bind),False,False,False,False,False,False)]
                    if cd_index is not None:
                        scan_cd_info[node_index]={CD_OK_ID:bool(cd_ok),CD_INDEX_ID:cd_index}
                parent_path=node_path

            explicit_nodes_add(node_index)

        subtree_sizes=[0]*len(fs_sizes)
        for index in range(len(fs_sizes)-1,0,-1):
            is_dir,is_file,is_symlink,is_bind,*_flags=lut_decode[fs_codes[index]]
            if is_dir and (
                index not in explicit_nodes or fs_sizes[index]==0
            ):
                fs_sizes[index]=subtree_sizes[index]
            parent_index=fs_parents[index]
            if parent_index>=0:
                subtree_sizes[parent_index]+=fs_sizes[index]

        for index in range(1,len(fs_names)):
            is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,cd_aborted,cd_empty,aux2=lut_decode[fs_codes[index]]
            if is_file:
                file_count+=1
                total_size+=fs_sizes[index]
            if is_dir:
                folder_count+=1
        record.header.quant_files=file_count
        record.header.quant_folders=folder_count
        record.header.scanned_size=total_size
        record.header.items_names=len(record.filenames)
        record.header.items_cd=len(customdata)
        customdata_stats_size=defaultdict(int)
        customdata_stats_refs=defaultdict(int)
        customdata_stats_size_get=customdata_stats_size.get
        customdata_stats_refs_get=customdata_stats_refs.get
        customdata_rules={
            cd_index:item[0] if isinstance(item,(tuple,list)) and item else 0
            for cd_index,item in enumerate(customdata)
        }
        customdata_rules_get=customdata_rules.get
        for item in customdata:
            if isinstance(item,(tuple,list)) and len(item)>2:
                rule_nr=item[0]
            else:
                rule_nr=0
            customdata_stats_size[rule_nr]=customdata_stats_size_get(rule_nr,0)+asizeof(item)
        for node_info in scan_cd_info.values():
            cd_index=node_info.get(CD_INDEX_ID)
            if cd_index is not None:
                rule_nr=customdata_rules_get(cd_index,0)
                customdata_stats_refs[rule_nr]=customdata_stats_refs_get(rule_nr,0)+1
        record.header.cde_stats_size=dict(customdata_stats_size)
        record.header.cde_stats_refs=dict(customdata_stats_refs)
        record.filestructure=()
        record.pack_data(
            results_queue_put or (lambda _message: None),
        )

    def get_wii_files_dict(self,import_filenames,progress_callback=None):
        #<?xml version="1.0" encoding="UTF-8"?>
        re_obj_header_search = re_compile(r'.*<\?(.*)\?>.*').search

        #<!-- Generated by WhereIsIt Report Generator 3.93 -->
        re_obj_comment_search = re_compile(r'.*<!--(.*)-->.*').search

        re_obj_report_search = re_compile(r'.*<REPORT Title="([^"]+)">').search

        re_obj_report_end_search = re_compile(r'.*</REPORT>').search

        re_obj_item_search = re_compile(r'.*<ITEM ItemType="([^"]+)">').search
        re_obj_item_end_search = re_compile(r'.*/ITEM>.*').search

        re_obj_desc_search = re_compile(r'.*<DESCRIPTION>(.+)</DESCRIPTION>.*').search
        re_obj_desc_begin_search = re_compile(r'.*<DESCRIPTION>(.*)').search
        re_obj_desc_end_search = re_compile(r'(.*)</DESCRIPTION>.*').search

        re_obj_name_search = re_compile(r'.*<NAME>(.+)</NAME>.*').search
        re_obj_ext_search = re_compile(r'.*<EXT>(.+)</EXT>.*').search
        re_obj_size_search = re_compile(r'.*<SIZE>(.+)</SIZE>.*').search
        re_obj_date_search = re_compile(r'.*<DATE>(.+)</DATE>.*').search
        re_obj_disk_name_search = re_compile(r'.*<DISK_NAME>(.+)</DISK_NAME>.*').search
        re_obj_disk_type_search = re_compile(r'.*<DISK_TYPE>(.+)</DISK_TYPE>.*').search
        re_obj_disk_num_search = re_compile(r'.*<DISK_NUM>(.+)</DISK_NUM>.*').search
        re_obj_disk_location_search = re_compile(r'.*<DISK_LOCATION>(.+)</DISK_LOCATION>.*').search
        re_obj_path_search = re_compile(r'.*<PATH>(.+)</PATH>.*').search
        re_obj_time_search = re_compile(r'.*<TIME>(.+)</TIME>.*').search
        re_obj_crc_search = re_compile(r'.*<CRC>(.+)</CRC>.*').search
        re_obj_category_search = re_compile(r'.*<CATEGORY>(.+)</CATEGORY>.*').search
        re_obj_flag_search = re_compile(r'.*<FLAG>(.+)</FLAG>.*').search

        #######################################################################

        aborted = False
        self.abort_action = False
        #l=0
        in_report=False
        in_item=False
        in_description=False
        item_type_is_file=False

        demo_str = '*** DEMO ***'

        wii_paths_dict = {}
        wii_paths_dict_per_disk = defaultdict(dict)

        wii_path_tuple_to_data = {}
        wii_path_tuple_to_data_per_disk = defaultdict(dict)

        filenames_set=set()
        filenames_set_per_disk=defaultdict(set)

        filenames_set_add = filenames_set.add

        cd_set=set()
        cd_set_per_disk=defaultdict(set)

        cd_set_add = cd_set.add

        known_disk_names=set()

        self.wii_import_known_disk_names_len = 0
        self.wii_import_files_counter = 0
        self.wii_import_folders_counter = 0
        self.wii_import_space = 0
        try:
            for file_index,import_filename in enumerate(import_filenames,1):
                file_size=getsize(import_filename)
                if progress_callback:
                    progress_callback(file_index,import_filename,0,file_size)
                with open(import_filename,"rt", encoding='utf-8', errors='ignore') as f:
                    self.wii_import_info_filename = import_filename
                    last_progress_time=[0]

                    def source_lines():
                        while line:=f.readline():
                            yield line
                            if progress_callback:
                                now=perf_counter()
                                if now-last_progress_time[0]>=0.1:
                                    progress_callback(
                                        file_index,
                                        import_filename,
                                        min(f.tell(),file_size),
                                        file_size,
                                    )
                                    last_progress_time[0]=now

                    for line in source_lines():
                        if self.abort_action:
                            aborted = True
                            break

                        try:
                            if in_report:
                                if in_item:
                                    if in_description:
                                        if match := re_obj_desc_end_search(line):
                                            item['description'].append(match.group(1))
                                            item['description'] = ''.join(item['description'])
                                            in_description=False
                                        else:
                                            item['description'].append(line)

                                        continue

                                    elif not item['description']:
                                        if match := re_obj_desc_search(line):
                                            item['description']=match.group(1)
                                            continue

                                        elif match := re_obj_desc_begin_search(line):
                                            in_description=True
                                            item['description'].append(match.group(1) + '\n')
                                            continue

                                    if not item['name']:
                                        if match := re_obj_name_search(line):
                                            item['name']=match.group(1)
                                            if item_type_is_file:
                                                self.wii_import_files_counter +=1
                                            else:
                                                self.wii_import_folders_counter +=1

                                            continue

                                    if not item['ext']:
                                        if match := re_obj_ext_search(line):
                                            item['ext'] = match.group(1)
                                            continue

                                    if not item['size']:
                                        if match := re_obj_size_search(line):
                                            try:
                                                size = int(match.group(1))

                                                item['size']=size

                                                if item_type_is_file:
                                                    self.wii_import_space += size
                                            except:
                                                item['size']=0
                                            continue

                                    if not item['date']:
                                        if match := re_obj_date_search(line):
                                            item['date']=match.group(1)
                                            continue

                                    if not item['disk_name']:
                                        if match := re_obj_disk_name_search(line):
                                            disk_name = match.group(1)
                                            item['disk_name'] = disk_name
                                            known_disk_names.add(disk_name)
                                            self.wii_import_known_disk_names_len = len(known_disk_names)
                                            continue

                                    if not item['disk_type']:
                                        if match := re_obj_disk_type_search(line):
                                            item['disk_type']=match.group(1)
                                            continue

                                    if not item['disk_num']:
                                        if match := re_obj_disk_num_search(line):
                                            item['disk_num']=match.group(1)
                                            continue

                                    if not item['disk_loc']:
                                        if match := re_obj_disk_location_search(line):
                                            item['disk_loc']=match.group(1)
                                            continue

                                    if not item['path']:
                                        if match := re_obj_path_search(line):
                                            item['path']=match.group(1)
                                            continue

                                    if not item['time']:
                                        if match := re_obj_time_search(line):
                                            item['time']=match.group(1)
                                            continue

                                    if not item['crc']:
                                        if match := re_obj_crc_search(line):
                                            item['crc']=match.group(1)
                                            continue

                                    if not item['category']:
                                        if match := re_obj_category_search(line):
                                            item['category']=match.group(1)
                                            continue

                                    if not item['flag']:
                                        if match := re_obj_flag_search(line):
                                            item['flag']=match.group(1)
                                            continue

                                    if re_obj_item_end_search(line):
                                        in_item=False
                                        in_description=False

                                        if item['type']=="Disk":
                                            self.log.warning(
                                                f'disk found :{item} -> incompatible kind of report:{import_filename}'
                                            )
                                            return [None,f'incompatible kind of report:{import_filename}']

                                        elif item['type']=="File" or item['type']=="Folder":
                                            if item['disk_name']!=demo_str and item['path']!=demo_str and item['name'] and item['name']!=demo_str and item['ext']!=demo_str and item['size']!=demo_str:
                                                disk_name = item['disk_name']
                                                path = item['path'].strip('\\').split('\\')

                                                fileame = item['name']
                                                if item['ext']:
                                                    fileame+='.' + item['ext']

                                                size = item['size']
                                                is_dir = bool(item['type']=="Folder")
                                                is_file = bool(item['type']=="File")
                                                is_symlink=False
                                                is_bind=False
                                                has_files=False

                                                if item['date'] and item['date']!=demo_str:
                                                    time_str=item['date']
                                                    if item['time']!=demo_str:
                                                        time_str += ' ' +  item['time']
                                                    try:
                                                        mtime=int(mktime(parse_datetime(time_str).timetuple()))
                                                    except Exception as te:
                                                        self.log.warning(f'time conv {time_str} error: {te}')
                                                        mtime=0
                                                else:
                                                    mtime=0

                                                #scan_like_data

                                                if description:=item['description']:
                                                    description = description.removeprefix('<![CDATA[').removesuffix(']]>')
                                                    #print('description:\n',item['description'],'\n',description,'\n')
                                                    cd_set_add(description)
                                                    cd_set_per_disk[disk_name].add(description)
                                                    sld_tuple = tuple([size,is_dir,is_file,is_symlink,is_bind,has_files,mtime,description])
                                                else:
                                                    sld_tuple = tuple([size,is_dir,is_file,is_symlink,is_bind,has_files,mtime,''])

                                                ############################################################

                                                path_splitted = [disk_name] + path + [fileame]
                                                path_splitted = [path_elem for path_elem in path_splitted if path_elem]

                                                next_dict = wii_paths_dict
                                                for filename in path_splitted:
                                                    filenames_set_add(filename)

                                                    if filename not in next_dict:
                                                        next_dict[filename] = {}
                                                    next_dict = next_dict[filename]

                                                wii_path_tuple_to_data[tuple(path_splitted)] = sld_tuple

                                                ############################################################
                                                path_splitted = path + [fileame]
                                                path_splitted = [path_elem for path_elem in path_splitted if path_elem]

                                                next_dict = wii_paths_dict_per_disk[disk_name]
                                                for filename in path_splitted:
                                                    filenames_set_per_disk[disk_name].add(filename)

                                                    if filename not in next_dict:
                                                        next_dict[filename] = {}
                                                    next_dict = next_dict[filename]

                                                wii_path_tuple_to_data_per_disk[disk_name][tuple(path_splitted)] = sld_tuple
                                                ############################################################
                                            else:
                                                pass
                                                #print(f'another item:{item}')

                                elif match := re_obj_item_search(line):
                                    in_item=True
                                    in_description=False
                                    item_type_is_file=bool(match.group(1)=="File")

                                    item = { 'ext':None,'date':None,'time':None,'path':None,'name':None,'disk_name':None,'disk_type':None,'disk_loc':None,'disk_num':None,'category':None,'crc':None,'flag':None,'size':0,'description':[],'type':match.group(1)}

                                elif re_obj_report_end_search(line):
                                    in_report=False
                                    in_item=False
                                    in_description=False
                                else:
                                    self.log.warning('parse problem 1')
                            elif re_obj_header_search(line) or re_obj_comment_search(line):
                                #print(f'recognize and ignored:{line}')
                                pass
                            else:
                                if match := re_obj_report_search(line):
                                    #print(f'report :"{match.group(1)}"')
                                    in_report=True
                                    in_item=False
                                    in_description=False
                                else:
                                    self.log.warning('IGNORING: %s',line)

                        except Exception as le:
                            self.log.warning('line exception: %r exception: %s',line,le)
                if progress_callback:
                    progress_callback(file_index,import_filename,file_size,file_size)

                    #<ITEM ItemType="Folder">
                    #    <NAME>$Recycle.Bin</NAME>
                    #    <SIZE>1918697428</SIZE>
                    #    <DATE>2023-04-27</DATE>
                    #    <DISK_NAME>c</DISK_NAME>
                    #    <DISK_TYPE>Hard disk</DISK_TYPE>
                    #    <PATH>\</PATH>
                    #    <DESCRIPTION><![CDATA[*** DEMO ***]]></DESCRIPTION>
                    #    <DISK_NUM>1</DISK_NUM>
                    #    <TIME>12:55:08</TIME>
                    #    <CRC>0</CRC>
                    #</ITEM>

            if aborted:
                return [None,'Aborted.']
            else:
                return filenames_set,filenames_set_per_disk,wii_path_tuple_to_data,wii_path_tuple_to_data_per_disk,wii_paths_dict,wii_paths_dict_per_disk,cd_set,cd_set_per_disk
        except Exception as ie:
            return [None,f'Error:{ie}']

    def vvv_data_to_scan_like_data(self,rows_set):

        def flat_to_tree(curr_dict,all_path_elems_par,size_par,mtime_par,descr_par):
            if len(all_path_elems_par)>1:
                top,*rest = all_path_elems_par

                if top in curr_dict:
                    try:
                        subdict=curr_dict[top][7]

                        flat_to_tree(subdict,rest,size_par,mtime_par,descr_par)
                    except Exception as e1:
                        print(f'{e1=}')
                else:
                    size=0
                    is_dir=1
                    is_file=0
                    is_symlink=0
                    is_bind=0
                    has_files=1
                    mtime=0

                    try:
                        subdict_new={}
                        flat_to_tree(subdict_new,rest,size_par,mtime_par,descr_par)

                        curr_dict[top]=[size,is_dir,is_file,is_symlink,is_bind,has_files,mtime,subdict_new]
                    except Exception as e2:
                        print(f'{e2=}')
            else:
                try:
                    filename=all_path_elems_par[0]

                    size=size_par
                    is_dir=0
                    is_file=1
                    is_symlink=0
                    is_bind=0
                    has_files=0
                    mtime=mtime_par

                    temp_list_ref=curr_dict[filename]=[size,is_dir,is_file,is_symlink,is_bind,has_files,mtime]

                    if descr_par:
                        new_elem={}
                        new_elem[CD_INDEX_ID]=cd_index
                        new_elem[CD_OK_ID]=True

                        temp_list_ref.append(new_elem)

                except Exception as e3:
                    print(f'{e3=}')

        customdataset={descr for path_elems,name,size,mtime,descr in rows_set}

        sld={} #scan like data
        filenames=set()
        for path_elems,name,size,mtime,descr in rows_set:
            all_path_elems=[elem for elem in [*path_elems,name] if elem]
            filenames.update(all_path_elems)
            flat_to_tree(sld,all_path_elems,size,mtime,descr)

        return filenames,sld,customdataset

    def caf_flat_entries(self,caf_names_dict):
        """Flatten Cathy folder IDs iteratively into path-based records."""
        entries=[]
        entries_append=entries.append
        stack=[(0,())]
        stack_append=stack.append
        stack_pop=stack.pop
        visited_folders=set()
        visited_folders_add=visited_folders.add
        caf_names_dict_get=caf_names_dict.get
        while stack:
            folder_id,parent_path=stack_pop()
            if folder_id in visited_folders:
                continue
            visited_folders_add(folder_id)
            try:
                rows=caf_names_dict_get(folder_id,())
                for date,length,name in rows:
                    path=parent_path+(name,)
                    mtime=int(date)
                    if length<0:
                        child_id=abs(length)
                        entries_append((path,0,True,False,False,False,mtime,None,False))
                        if child_id not in visited_folders:
                            stack_append((child_id,path))
                    else:
                        entries_append((path,int(length),False,True,False,False,mtime,None,False))
            except Exception as exc:
                self.log.warning('Cathy flat import error: %s',exc)
        return entries

    def caf_flat_entries_multi(self,caf_names_dict_dict):
        entries=[]
        for cafname,data in caf_names_dict_dict.items():
            (
                _version,created,_device,_volume,_alias,_serial_number,_comment,
                _free_size,_archive,caf_names_dict,
            )=data
            entries.append(((cafname,),0,True,False,False,False,int(created),None,False))
            volume_entries=self.caf_flat_entries(caf_names_dict)
            entries.extend(((cafname,)+tuple(item[0]),*item[1:]) for item in volume_entries)
        return entries

    def convert_data(self,i,caf_names_dict):
        this_level_data = {}
        try:
            for date, m_lLength, m_pszName in caf_names_dict[i]:
                mtime=int(date)

                if m_lLength<0:
                    #[size,is_dir,is_file,is_symlink,is_bind,has_files,mtime,subdict]
                    this_level_data[m_pszName]= [0,True,False,False,False,True,mtime,self.convert_data(abs(m_lLength),caf_names_dict)]
                else:
                    #scan_like_data[name] = [size,is_dir,is_file,is_symlink,is_bind,has_files,mtime]
                    this_level_data[m_pszName]=[int(m_lLength),False,True,False,False,False,mtime]
        except Exception as e:
            print('ERROR:',e)

        return this_level_data

    def caf_data_to_scan_like_data(self, caf_names_dict):
        return self.convert_data(0,caf_names_dict)

    def caf_data_to_scan_like_data_multi(self, caf_names_dict_dict):
        level_zero_data={}
        for cafname,(caf_names_dict,m_sVersion, m_timeDate, m_strDevice, m_strVolume, m_strAlias, m_dwSerialNumber, m_strComment, m_fFreeSize, m_sArchive) in caf_names_dict_dict.items():

            #[size,is_dir,is_file,is_symlink,is_bind,has_files,mtime,subdict]
            level_zero_data[cafname]= [0,True,False,False,False,True,m_timeDate,self.convert_data(abs(0),caf_names_dict)]

        return level_zero_data

    def wii_data_to_scan_like_data(self,path_list,curr_dict_ref,scan_like_data,customdata_helper):
        #path_list_tuple = tuple(path_list)

        try:
            for name,val in curr_dict_ref.items():

                dict_entry={}

                sub_path_list = path_list + [name]
                sub_path_list_tuple = tuple(sub_path_list)

                try:
                    size,is_dir,is_file,is_symlink,is_bind,has_files,mtime,cd = self.wii_path_tuple_to_data[sub_path_list_tuple]
                    if cd:
                        cd_field=(0,0,cd)

                        try:
                            cd_index=customdata_helper[cd_field]
                        except Exception as cd_e:
                            self.log.warning('custom data index lookup failed: %s',cd_e)

                except Exception as e1:
                    #print(f'{e1=}')
                    #tylko topowy albo niekompletny ?
                    cd=None
                    cd_index=0
                    size=0
                    is_dir = True
                    is_file = False
                    is_symlink = False
                    is_bind = False
                    mtime = 0

                if is_dir:
                    self.wii_data_to_scan_like_data(sub_path_list,val,dict_entry,customdata_helper)

                if dict_entry:
                    has_files = True
                else:
                    has_files = False

                if is_dir and not has_files and size>0:
                    is_dir=False
                    is_file=True

                temp_list_ref = scan_like_data[name] = [size,is_dir,is_file,is_symlink,is_bind,has_files,mtime]

                if dict_entry:
                    temp_list_ref.append(dict_entry)

                if cd:
                    new_elem={}
                    new_elem[CD_INDEX_ID]=cd_index
                    new_elem[CD_OK_ID]=True

                    temp_list_ref.append(new_elem)

        except Exception as e:
            self.log.warning('wii_data_to_scan_like_data error: %s',e)
