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

class LibrerCoreImportDataMixin:
    def build_imported_fs(self,record,entries):
        nodes={():0}
        names=['']
        sizes=[0]
        times=[0]
        parents=[-1]
        metadata=[(True,False,False,False,None,False)]

        for path,size,is_dir,is_file,is_symlink,is_bind,mtime,cd_index,cd_ok in entries:
            path=tuple(component for component in path if component not in ('',None))
            if not path:
                continue
            parent_path=()
            for depth,name in enumerate(path):
                node_path=parent_path+(name,)
                node_index=nodes.get(node_path)
                if node_index is None:
                    node_index=len(names)
                    nodes[node_path]=node_index
                    names.append(name)
                    sizes.append(0)
                    times.append(0)
                    parents.append(nodes[parent_path])
                    metadata.append((True,False,False,False,None,False))
                if depth==len(path)-1:
                    sizes[node_index]=int(size or 0)
                    times[node_index]=int(mtime or 0)
                    metadata[node_index]=(bool(is_dir),bool(is_file),bool(is_symlink),bool(is_bind),cd_index,bool(cd_ok))
                parent_path=node_path

        children_by_parent=defaultdict(list)
        for index,parent in enumerate(parents):
            if parent>=0:
                children_by_parent[parent].append(index)

        codes=[LUT_encode[(True,False,False,False,False,bool(children_by_parent.get(0)),False,False,False,False)]]
        references_cd=0
        for index in range(1,len(names)):
            is_dir,is_file,is_symlink,is_bind,cd_index,cd_ok=metadata[index]
            has_files=bool(children_by_parent.get(index))
            has_cd=cd_index is not None
            references_cd+=int(has_cd)
            codes.append(LUT_encode[(is_dir,is_file,is_symlink,is_bind,has_cd,has_files,cd_ok,False,False,False)])
        for siblings in children_by_parent.values():
            siblings.sort(key=lambda index:(codes[index],sizes[index],times[index]))

        order=[0]
        stack=[0]
        while stack:
            parent=stack.pop()
            children=children_by_parent.get(parent,())
            order.extend(children)
            folders=[index for index in children if children_by_parent.get(index)]
            stack.extend(reversed(folders))
        old_to_new={old:new for new,old in enumerate(order)}

        record.fs_names=tuple(names[index] for index in order)
        record.fs_codes=tuple(codes[index] for index in order)
        record.fs_sizes=tuple(sizes[index] for index in order)
        record.fs_times=tuple(times[index] for index in order)
        record.fs_cd_nrs=tuple(metadata[index][4] for index in order)
        record.fs_parents=tuple(-1 if parents[index]<0 else old_to_new[parents[index]] for index in order)
        record.filestructure=()
        record.header.references_names=max(0,len(order)-1)
        record.header.references_cd=references_cd
        record.header.items_names=len(record.filenames)
        record.header.items_cd=len(record.customdata)
        record.header.quant_files=sum(bool(metadata[index][1]) for index in range(1,len(names)))
        record.header.quant_folders=sum(bool(metadata[index][0]) for index in range(1,len(names)))
        record.header.sum_size=sum(sizes[index] for index in range(1,len(names)) if metadata[index][1])

    def get_wii_files_dict(self,import_filenames):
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
            for import_filename in import_filenames:
                with open(import_filename,"rt", encoding='utf-8', errors='ignore') as f:
                    self.wii_import_info_filename = import_filename
                    for line in f:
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
                                            print(f'disk found :{item} -> incompatible kind of report:{import_filename}')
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
                                                        print(f'time conv {time_str} error: {te}')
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
                                    print('parse problem 1')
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
                                    print('IGNORING:',line)

                        except Exception as le:
                            print(f'line exception: "{line}" exception: {le}')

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
        stack=[(0,())]
        visited_folders=set()
        while stack:
            folder_id,parent_path=stack.pop()
            if folder_id in visited_folders:
                continue
            visited_folders.add(folder_id)
            try:
                rows=caf_names_dict.get(folder_id,())
                for date,length,name in rows:
                    path=parent_path+(name,)
                    mtime=int(date)
                    if length<0:
                        child_id=abs(length)
                        entries.append((path,0,True,False,False,False,mtime,None,False))
                        if child_id not in visited_folders:
                            stack.append((child_id,path))
                    else:
                        entries.append((path,int(length),False,True,False,False,mtime,None,False))
            except Exception as exc:
                print('Cathy flat import error:',exc)
        return entries

    def caf_flat_entries_multi(self,caf_names_dict_dict):
        entries=[]
        for cafname,data in caf_names_dict_dict.items():
            caf_names_dict,m_sVersion,m_timeDate,*_rest=data
            entries.append(((cafname,),0,True,False,False,False,int(m_timeDate),None,False))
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
                            print(f'{cd_e=}')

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
            print('wii_data_to_scan_like_data error:',e)
