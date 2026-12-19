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

from os import name as os_name
import re
from tkinter import Frame,Label,BooleanVar,DoubleVar,IntVar,StringVar,Toplevel,Canvas,Text,TclError,messagebox
from tkinter.ttk import Button,Scrollbar,Progressbar,Checkbutton,Entry,Combobox,Radiobutton,Scale

GEOMETRY_CONFIG_KEY='dialog_geometries'

def set_geometry_by_parent(widget,parent):
    screen_x=widget.winfo_vrootx()
    screen_y=widget.winfo_vrooty()
    x_offset=int(
        parent.winfo_rootx()+0.5*(parent.winfo_width()-widget.winfo_width())
    )-screen_x
    y_offset=int(
        parent.winfo_rooty()+0.5*(parent.winfo_height()-widget.winfo_height())
    )-screen_y

    widget.geometry(f'{x_offset:+d}{y_offset:+d}')

def raise_window_and_keep_visible(widget):
    try:
        if not widget.winfo_exists():
            return

        if widget.state()=='iconic':
            widget.deiconify()
        widget.update_idletasks()
        screen_width=widget.winfo_vrootwidth() or widget.winfo_screenwidth()
        screen_height=widget.winfo_vrootheight() or widget.winfo_screenheight()
        screen_x=widget.winfo_vrootx()
        screen_y=widget.winfo_vrooty()
        if screen_width<=0 or screen_height<=0:
            widget.lift()
            return

        min_width,min_height=widget.minsize()
        if min_width>screen_width or min_height>screen_height:
            widget.minsize(
                min(min_width,screen_width),
                min(min_height,screen_height),
            )

        current_width=widget.winfo_width()
        current_height=widget.winfo_height()
        width=current_width if current_width>1 else widget.winfo_reqwidth()
        height=current_height if current_height>1 else widget.winfo_reqheight()
        width=min(max(width,min_width,1),screen_width)
        height=min(max(height,min_height,1),screen_height)
        current_x=widget.winfo_rootx()
        current_y=widget.winfo_rooty()
        x=max(screen_x,min(current_x,screen_x+screen_width-width))
        y=max(screen_y,min(current_y,screen_y+screen_height-height))

        if (width,height,x,y)!=(current_width,current_height,current_x,current_y):
            widget.geometry(
                f'{width}x{height}{x-screen_x:+d}{y-screen_y:+d}'
            )
            widget.update_idletasks()

        widget.lift()
    except TclError:
        return

locked_by_child={}

class GenericDialog:
    def __init__(self,parent,icon,bg_color,title,pre_show=None,post_close=None,min_width=600,min_height=400,geometry_key=None,modal=True):
        self.bg_color=bg_color
        self.modal=modal

        self.icon = icon
        self.widget = widget = Toplevel(parent,bg=self.bg_color,bd=0, relief='flat')
        widget.withdraw()
        widget.update()
        widget.protocol("WM_DELETE_WINDOW", lambda : self.hide())

        global locked_by_child
        locked_by_child[widget]=None

        self.set_mins(min_width,min_height)

        self.focus=None

        widget.iconphoto(False, *icon)

        widget.title(title)
        widget.bind('<Escape>', lambda event : self.hide() )
        widget.bind('<KeyPress-Return>', self.return_bind)
        widget.bind('<KeyPress-KP_Enter>', self.return_bind)
        widget.bind('<FocusIn>', self.focusin)
        self.return_bind_tag=f'dialog-default-return-{id(self)}'
        widget.bind_class(self.return_bind_tag,'<KeyPress-Return>',self.return_bind)
        widget.bind_class(self.return_bind_tag,'<KeyPress-KP_Enter>',self.return_bind)

        self.parent=parent
        self.geometry_key=geometry_key
        self.remember_geometry=True
        self.visibility_changed=None
        try:
            self.geometry_config=self.parent._root().dialog_geometry_config
        except Exception:
            self.geometry_config=None

        self.pre_show=pre_show
        self.post_close=post_close

        self.area_main = Frame(widget,bg=self.bg_color)
        self.area_main.pack(side='top',expand=1,fill='both')

        #only grid here
        self.area_main.grid_columnconfigure(0, weight=1)

        self.area_buttons_all = Frame(widget,bg=self.bg_color)
        self.area_buttons_all.pack(side='bottom',expand=0,fill='x')

        self.area_buttons = Frame(self.area_buttons_all,bg=self.bg_color)
        self.area_buttons.grid(row=0,column=3,sticky='we')

        self.area_mark = Frame(self.area_buttons_all,bg=self.bg_color)
        self.area_mark.grid(row=0,column=0,sticky='we')

        self.area_dummy = Frame(self.area_buttons_all,bg=self.bg_color)
        self.area_dummy.grid(row=0,column=5,sticky='we')

        self.area_buttons_all.grid_columnconfigure(2, weight=1)
        self.area_buttons_all.grid_columnconfigure(4, weight=1)

        self.wait_var=BooleanVar()
        self.wait_var.set(False)

        self.do_command_after_show=None
        self.command_on_close=None
        self.default_action=None

    def clip_copy(self,what):
        self.widget.clipboard_clear()
        self.widget.clipboard_append(what)

    def copy_selection(self,event,text_widget=None):
        source_widget=text_widget or event.widget
        try:
            selection=source_widget.get('sel.first','sel.last')
        except Exception:
            return 'break'

        self.clip_copy(selection)
        return 'break'

    def bind_copy_shortcuts(self,text_widget):
        text_widget.configure(exportselection=False)
        saved_selection=[None]

        def preserve_selection(event):
            try:
                saved_selection[0]=(text_widget.index('sel.first'),text_widget.index('sel.last'))
            except Exception:
                saved_selection[0]=None

            if saved_selection[0]:
                start,end=saved_selection[0]
                text_widget.after_idle(
                    lambda: text_widget.tag_add('sel',start,end)
                    if text_widget.winfo_exists() else None
                )
            return 'break'

        def copy_command(event):
            try:
                selection=text_widget.get('sel.first','sel.last')
            except Exception:
                bounds=saved_selection[0]
                if not bounds:
                    return 'break'
                selection=text_widget.get(*bounds)

            self.clip_copy(selection)
            return 'break'

        for sequence in ('<Control-c>','<Control-Insert>'):
            text_widget.bind(sequence,copy_command)
            self.widget.bind(sequence,copy_command)
        for sequence in ('<KeyPress-Control_L>','<KeyPress-Control_R>'):
            text_widget.bind(sequence,preserve_selection)
            self.widget.bind(sequence,preserve_selection)

    def set_mins(self,min_width,min_height):
        self.min_width=min_width
        self.min_height=min_height
        self.widget.minsize(min_width, min_height)

    def get_geometry_key(self):
        if self.geometry_key:
            return self.geometry_key
        return self.get_legacy_geometry_key()

    def get_legacy_geometry_key(self):
        parent_top=self.parent.winfo_toplevel()
        parent_title='main' if parent_top==self.parent._root() else parent_top.title()
        return f'{self.__class__.__name__}:{parent_title}:{self.widget.title()}'

    def get_saved_geometry(self):
        if not self.remember_geometry or not self.geometry_config:
            return None
        geometry_map=self.geometry_config.cfg.get(GEOMETRY_CONFIG_KEY,{})
        geometry=geometry_map.get(self.get_geometry_key()) if isinstance(geometry_map,dict) else None
        if not geometry and not self.geometry_key and isinstance(geometry_map,dict):
            geometry=geometry_map.get(self.get_legacy_geometry_key())
        if not geometry and self.get_geometry_key()=='search_results':
            geometry=self.geometry_config.cfg.get('geometry_search')
        if not geometry:
            return None
        return self.normalize_saved_geometry(geometry)

    def normalize_saved_geometry(self,geometry):
        match=re.fullmatch(r'(\d+)x(\d+)([+-]\d+)([+-]\d+)',str(geometry))
        if not match:
            return None

        screen_width=self.widget.winfo_vrootwidth() or self.widget.winfo_screenwidth()
        screen_height=self.widget.winfo_vrootheight() or self.widget.winfo_screenheight()
        screen_x=self.widget.winfo_vrootx()
        screen_y=self.widget.winfo_vrooty()
        if screen_width<=0 or screen_height<=0:
            return None

        required_width=max(self.min_width,self.area_buttons_all.winfo_reqwidth())
        min_width=min(required_width,screen_width)
        min_height=min(self.min_height,screen_height)
        width=min(max(int(match.group(1)),min_width),screen_width)
        height=min(max(int(match.group(2)),min_height),screen_height)

        x_offset=int(match.group(3))
        y_offset=int(match.group(4))
        x=screen_x + (screen_width-width+x_offset if match.group(3).startswith('-') else x_offset)
        y=screen_y + (screen_height-height+y_offset if match.group(4).startswith('-') else y_offset)
        if x<screen_x or y<screen_y or x+width>screen_x+screen_width or y+height>screen_y+screen_height:
            return None

        return f'{width}x{height}{x-screen_x:+d}{y-screen_y:+d}'

    def refresh_layout(self):
        widget=self.widget
        if not widget.winfo_exists():
            return
        widget.update_idletasks()

        screen_width=widget.winfo_vrootwidth() or widget.winfo_screenwidth()
        screen_height=widget.winfo_vrootheight() or widget.winfo_screenheight()
        if screen_width<=0 or screen_height<=0:
            return

        required_width=max(self.min_width,self.area_buttons_all.winfo_reqwidth())
        widget.minsize(min(required_width,screen_width),min(self.min_height,screen_height))

        if widget.state()=='withdrawn':
            return
        width=max(widget.winfo_width(),min(required_width,screen_width))
        height=max(widget.winfo_height(),min(self.min_height,screen_height))
        if width!=widget.winfo_width() or height!=widget.winfo_height():
            widget.geometry(f'{width}x{height}')
            widget.update_idletasks()
            set_geometry_by_parent(widget,self.parent)

    def save_geometry(self):
        if not self.remember_geometry or not self.geometry_config:
            return
        geometry_map=self.geometry_config.cfg.get(GEOMETRY_CONFIG_KEY,{})
        if not isinstance(geometry_map,dict):
            geometry_map={}
        geometry_map[self.get_geometry_key()]=self.widget.geometry()
        self.geometry_config.set(GEOMETRY_CONFIG_KEY,geometry_map)

    def return_bind(self,event):
        if self.default_action:
            self.default_action()
        return 'break'

    def bind_return_action(self,widget):
        if str(widget.winfo_toplevel())!=str(self.widget):
            return

        bindtags=widget.bindtags()
        if self.return_bind_tag not in bindtags:
            widget.bindtags((self.return_bind_tag,*bindtags))

    def unlock(self):
        self.wait_var.set(True)

    def focusin(self,event=None):
        if event is not None:
            self.bind_return_action(event.widget)

        global locked_by_child
        #print('\nlocked_by_child\n',[print(k,v) for k,v in locked_by_child.items()])
        if child_widget := locked_by_child[self.widget]:
            raise_window_and_keep_visible(child_widget)
            child_widget.focus_set()
        else:
            raise_window_and_keep_visible(self.widget)

    def activate(self):
        state=self.widget.state()
        if state=='withdrawn':
            return False
        if state=='iconic':
            self.widget.deiconify()

        raise_window_and_keep_visible(self.widget)
        if self.focus and self.focus.winfo_exists():
            self.bind_return_action(self.focus)
            self.focus.focus_set()
        return True

    def show(self,wait=True,*,defer_updates=False):
        if self.modal:
            self.parent.config(cursor="watch")
            if not defer_updates:
                self.parent.update()

        widget = self.widget

        if self.modal and self.pre_show:
            self.pre_show(new_widget=widget)

        if self.modal:
            widget.wm_transient(self.parent)
        else:
            widget.wm_transient('')

        global locked_by_child
        if self.modal:
            locked_by_child[self.parent]=widget
            self.focus_restore=True
            self.pre_focus=self.parent.focus_get()
        else:
            self.focus_restore=False
            self.pre_focus=None

        if not defer_updates:
            widget.update()
        self.refresh_layout()
        saved_geometry=self.get_saved_geometry()
        if saved_geometry:
            widget.geometry(saved_geometry)
        else:
            set_geometry_by_parent(widget,self.parent)

        self.wait_var.set(False)
        self.res_bool=False
        was_visible=widget.state()!='withdrawn'

        try:
            widget.deiconify()
            if not was_visible and self.visibility_changed:
                self.visibility_changed(True)
            if not defer_updates:
                widget.update()
        except Exception as e:
            print(e)

        if not saved_geometry:
            set_geometry_by_parent(widget,self.parent)

        self.activate()

        if self.do_command_after_show:
            commnad_res = self.do_command_after_show()

            if commnad_res:
                self.hide()
                return

        #windows re-show workaround
        try:
            widget.iconphoto(False, *self.icon)
        except Exception as e:
            print(e)

        if wait and self.modal:
            widget.wait_variable(self.wait_var)

    def hide(self,force_hide=False):
        widget = self.widget

        global locked_by_child
        if locked_by_child[widget]:
            return

        self.save_geometry()

        if not force_hide and self.command_on_close:
            self.command_on_close()
        else:
            #widget.grab_release()

            was_visible=widget.state()!='withdrawn'
            widget.withdraw()
            if was_visible and self.visibility_changed:
                self.visibility_changed(False)

            try:
                widget.update()
            except Exception as e:
                pass

            if self.modal:
                locked_by_child[self.parent]=None

            if self.modal and self.post_close:
                self.post_close()

            if self.focus_restore:
                if self.pre_focus:
                    self.pre_focus.focus_set()
                else:
                    self.parent.focus_set()

            self.wait_var.set(True)
            if self.modal:
                self.parent.config(cursor="")

class LabelDialog(GenericDialog):
    def __init__(self,parent,icon,bg_color,pre_show=None,post_close=None,min_width=300,min_height=120,modal=True):
        super().__init__(
            parent,
            icon,
            bg_color,
            '',
            pre_show,
            post_close,
            min_width,
            min_height,
            modal=modal,
        )

        self.label = Label(self.area_main, text='',justify='center',bg=self.bg_color)
        self.label.grid(row=0,column=0,padx=5,pady=5)

        self.cancel_button=Button(self.area_buttons, text='OK', width=14, command=super().hide )
        self.cancel_button.pack(side='bottom', anchor='n',padx=5,pady=5)

        self.focus=self.cancel_button
        self.default_action=self.cancel_button.invoke

    def show(self,title='',message=''):
        self.widget.title(title)
        self.label.configure(text=message)

        super().show()

class _DialogOkAction:
    def ok(self):
        self.res_bool = True
        self.wait_var.set(True)
        super().hide()

    def return_bind(self,event):
        self.ok()
        return 'break'


class _InputDialogOkAction(_DialogOkAction):
    def ok(self):
        self.res_str = self.entry_val.get()
        super().ok()


class LabelDialogQuestion(_DialogOkAction, LabelDialog):
    def __init__(self,parent,icon,bg_color,pre_show=None,post_close=None,min_width=300,min_height=200,image=''):
        super().__init__(parent,icon,bg_color,pre_show,post_close,min_width,min_height)

        self.cancel_button.configure(text='Cancel')
        self.cancel_button.pack(side='left', anchor='n',padx=5,pady=5)

        self.ok_button=Button(self.area_buttons, text='OK', width=13, command=self.ok,image=image, compound='left' )
        self.ok_button.pack(side='right', anchor='n',padx=5,pady=5)

        self.focus=self.cancel_button

    def show(self,title='',message=''):
        self.res_bool=False
        super().show(title,message)

class ForeignImportDialog(_DialogOkAction, LabelDialog):
    """Ask whether foreign catalogs become one record or separate records.

    The name entry is enabled only for the combined mode. ``res_bool``,
    ``res_separate``, ``res_name``, ``res_compression`` and ``res_group``
    describe the choice.
    """

    def __init__(self,parent,icon,bg_color,pre_show=None,post_close=None,min_width=480,min_height=240):
        super().__init__(parent,icon,bg_color,pre_show,post_close,min_width,min_height)

        self.label.configure(justify='left',anchor='w')

        self.mode_var=StringVar(value='combined')
        self.name_var=StringVar()
        self.group_var=StringVar()
        self.compression_var=IntVar(value=9)
        self.empty_name_message='Enter a record name.'

        self.combined_radio=Radiobutton(
            self.area_main,text='One combined record',variable=self.mode_var,
            value='combined',command=self.mode_changed,
        )
        self.separate_radio=Radiobutton(
            self.area_main,text='Separate records for each input',variable=self.mode_var,
            value='separate',command=self.mode_changed,
        )
        self.combined_radio.grid(row=1,column=0,columnspan=2,padx=5,pady=2,sticky='w')
        self.separate_radio.grid(row=2,column=0,columnspan=2,padx=5,pady=2,sticky='w')

        self.name_label=Label(self.area_main,text='Record name:',bg=self.bg_color,anchor='w')
        self.name_entry=Entry(self.area_main,textvariable=self.name_var)
        self.name_label.grid(row=3,column=0,padx=5,pady=2,sticky='w')
        self.name_entry.grid(row=3,column=1,padx=5,pady=2,sticky='news')

        self.compression_label=Label(self.area_main,text='Compression:',bg=self.bg_color,anchor='w')
        self.compression_scale=Scale(
            self.area_main,variable=self.compression_var,orient='horizontal',
            from_=0,to=22,length=150,style='TScale',
        )
        self.compression_value=Label(
            self.area_main,textvariable=self.compression_var,width=3,
            bg=self.bg_color,relief='ridge',
        )
        self.compression_label.grid(row=4,column=0,padx=5,pady=2,sticky='w')
        self.compression_scale.grid(row=4,column=1,padx=4,pady=2)
        self.compression_value.grid(row=4,column=2,sticky='e',padx=4,pady=2)

        self.group_label=Label(self.area_main,text='Import group (blank for no group):',bg=self.bg_color,anchor='w')
        self.group_combobox=Combobox(
            self.area_main,textvariable=self.group_var,justify='left',state='normal',
        )
        self.group_label.grid(row=5,column=0,padx=5,pady=2,sticky='w')
        self.group_combobox.grid(row=5,column=1,columnspan=2,padx=4,pady=2,sticky='news')

        self.error_label=Label(self.area_main,text='',bg=self.bg_color,fg='red',anchor='w')
        self.error_label.grid(row=6,column=0,columnspan=3,padx=5,pady=2,sticky='w')

        self.cancel_button.configure(text='Cancel')
        self.cancel_button.pack(side='right',anchor='n',padx=5,pady=5)
        self.ok_button=Button(self.area_buttons,text='OK',width=14,command=self.ok)
        self.ok_button.pack(side='left',anchor='n',padx=5,pady=5)

        self.area_main.grid_columnconfigure(1,weight=1)
        self.focus=self.name_entry

    def mode_changed(self):
        self.name_entry.configure(state='normal' if self.mode_var.get()=='combined' else 'disabled')
        self.error_label.configure(text='')

    def ok(self):
        name=self.name_var.get().strip()
        separate=self.mode_var.get()=='separate'
        if not separate and not name:
            self.error_label.configure(text=self.empty_name_message)
            return
        try:
            compression=int(self.compression_var.get())
        except (TypeError,ValueError):
            compression=9
        self.res_separate=separate
        self.res_name='' if separate else name
        self.res_compression=compression
        self.res_group=self.group_var.get() or None
        super().ok()

    def show(
        self,title='',message='',initial_name='',compression=9,
        default_separate=False,empty_name_message=None,initial_group=None,
    ):
        self.res_bool=False
        self.res_separate=False
        self.res_name=''
        self.res_compression=compression
        self.res_group=None
        self.mode_var.set('separate' if default_separate else 'combined')
        self.name_var.set(initial_name or '')
        self.group_var.set(initial_group or '')
        self.compression_var.set(int(compression))
        if empty_name_message:
            self.empty_name_message=empty_name_message
        self.error_label.configure(text='')
        self.label.configure(text=message)
        self.mode_changed()
        self.focus=self.separate_radio if default_separate else self.name_entry
        super().show(title,message)

class ProgressDialog(GenericDialog):
    MESSAGE_LINE_WIDTH=72
    MESSAGE_ICON_HEIGHT=32

    def __init__(self,parent,icon,bg_color,pre_show=None,post_close=None,min_width=550,min_height=200,ShowProgress=True,ShowCompressionProgress=False):
        super().__init__(parent,icon,bg_color,'',pre_show,post_close,min_width,min_height)

        self.lab={}
        self.prev_text={}
        self.prev_image={}
        for i in range(5):
            self.lab[i] = Label(
                self.area_main,
                text='',
                width=self.MESSAGE_LINE_WIDTH,
                height=1,
                justify='center',
                anchor='center',
                wraplength=0,
                bg=self.bg_color,
            )
            self.lab[i].grid(row=i+1,column=0,padx=5,sticky='news' if i==2 else 'ew')
            self.prev_text[i]=''
            self.prev_image[i]=None
            self.area_main.grid_rowconfigure(
                i+1,
                weight=0,
                minsize=self.MESSAGE_ICON_HEIGHT if i==2 else 0,
            )

        self.abort_button=Button(self.area_buttons, text='Abort', width=10,command=lambda : self.hide() )
        self.abort_single_button=Button(self.area_buttons, text='Abort single file', width=10,command=lambda : self.hide() )

        self.abort_button.pack(side='left', anchor='w',padx=5,pady=5)
        #self.abort_single_button.pack(side='right', anchor='e',padx=5,pady=5)

        frame_0=Frame(self.area_main,bg=self.bg_color)
        if ShowProgress:
            frame_0.grid(row=0, column=0, sticky='news')
            self.area_main.grid_rowconfigure(0,weight=0)

        self.progr1var = DoubleVar()
        self.progr1=Progressbar(frame_0,orient='horizontal',length=100, mode='determinate',variable=self.progr1var)
        self.progr1.grid(row=0,column=1,padx=1,pady=4,sticky='news')

        self.lab_l1=Label(frame_0,width=22,height=1,bg=self.bg_color)
        self.lab_l1.grid(row=0,column=0,padx=1,pady=4)
        self.lab_l1.config(text='l1')

        self.lab_r1=Label(frame_0,width=22,height=1,bg=self.bg_color)
        self.lab_r1.grid(row=0,column=2,padx=1,pady=4)
        self.lab_r1.config(text='r1')

        self.progr2var = DoubleVar()
        self.progr2=Progressbar(frame_0,orient='horizontal',length=100, mode='determinate',variable=self.progr2var)
        self.progr2.grid(row=1,column=1,padx=1,pady=4,sticky='news')

        self.lab_l2=Label(frame_0,width=22,height=1,bg=self.bg_color)
        self.lab_l2.grid(row=1,column=0,padx=1,pady=4)
        self.lab_l2.config(text='l2')

        self.lab_r2=Label(frame_0,width=22,height=1,bg=self.bg_color)
        self.lab_r2.grid(row=1,column=2,padx=1,pady=4)
        self.lab_r2.config(text='r2')

        self.progr3var=DoubleVar()
        self.progr3=Progressbar(frame_0,orient='horizontal',length=100,mode='determinate',variable=self.progr3var)
        self.lab_l3=Label(frame_0,width=22,height=1,bg=self.bg_color)
        self.lab_r3=Label(frame_0,width=22,height=1,bg=self.bg_color)
        if ShowCompressionProgress:
            self.progr3.grid(row=2,column=1,padx=1,pady=4,sticky='news')
            self.lab_l3.grid(row=2,column=0,padx=1,pady=4)
            self.lab_r3.grid(row=2,column=2,padx=1,pady=4)

        frame_0.grid_columnconfigure(1, weight=1)

        self.focus=self.abort_button

        self.message_prev=''
        self.lab_r1_str_prev=''
        self.lab_r2_str_prev=''
        self.time_without_busy_sign=0
        self.ps_index=0

    def update_lab_image(self,i,image):
        if image != self.prev_image[i]:
            self.prev_image[i]=image
            self.prev_text[i]='xx'
            self.lab[i].configure(
                text='',
                image=image,
                height=max(self.MESSAGE_ICON_HEIGHT,image.height()) if i==2 else 1,
            )
            return True
        return False

    def update_lab_text(self,i,text):
        text=str(text).replace('\r',' ').replace('\n',' | ')
        if len(text)>self.MESSAGE_LINE_WIDTH:
            text=text[:self.MESSAGE_LINE_WIDTH-1]+'…'
        if text != self.prev_text[i]:
            self.prev_text[i]=text
            self.prev_image[i]=None
            self.lab[i].configure(image='',text=text,height=1)
            return True
        return False

    def show(self,title='',wait=False):
        self.widget.title(title)
        super().show(wait)

class TextDialogInfo(GenericDialog):
    def text_vsb_set(self,v1,v2):
        if v1=='0.0' and v2=='1.0':
            self.text_vsb.grid_remove()
        else:
            self.text_vsb.set(v1,v2)
            self.text_vsb.grid()

    def __init__(self,parent,icon,bg_color,pre_show=None,post_close=None,min_width=1000,min_height=600,modal=True):
        super().__init__(parent,icon,bg_color,'',pre_show,post_close,min_width,min_height,modal=modal)

        self.message = ''
        self.copy_message_title = 'Copy'
        self.copy_message_text = 'Copied to clipboard.'

        self.uplabel = Label(self.area_main,bg=self.bg_color,relief='groove', bd=2,anchor='w', justify='left')
        ############################################

        scrolled_text_frame = Frame(self.area_main,bg=self.bg_color)
        scrolled_text_frame.grid(row=1,column=0,sticky='nsew',padx=2,pady=5)

        scrolled_text_frame.grid_rowconfigure(0, weight=1)
        scrolled_text_frame.grid_columnconfigure(0, weight=1)

        self.text = Text(scrolled_text_frame, bg='white',relief='groove',bd=2)
        self.text.grid(row=0, column=0, sticky="nsew")
        self.bind_copy_shortcuts(self.text)

        self.text_vsb = Scrollbar(scrolled_text_frame, command=self.text.yview, orient="vertical")
        self.text_vsb.grid(row=0, column=1, sticky="ns")

        self.text.configure(yscrollcommand=self.text_vsb_set)

        ############################################
        self.text.tag_configure('found', background='yellow')
        self.text.tag_configure('found_sel', background='orange')

        self.area_main.grid_rowconfigure(1, weight=1)
        self.area_main.grid_columnconfigure(0, weight=1)

        self.cancel_button=Button(self.area_buttons, text='Close', width=14, command=super().hide )
        self.default_action=self.cancel_button.invoke

        self.area_buttons_edge=Frame(self.area_buttons_all,bg=self.bg_color)
        self.area_buttons_edge.grid(row=0,column=6,sticky='e')
        self.area_buttons_all.grid_columnconfigure(6, weight=1)
        self.copy_button=Button(
            self.area_buttons_edge,
            text='Copy',
            width=14,
            style='Icon.TButton',
            padding=2,
            command=self.clip_copy_message,
        )
        self.copy_button.pack(side='right',padx=2,pady=2)
        self.cancel_button.pack(side='right', anchor='e',padx=2,pady=5,fill='both')

        self.text_search_next_button=Button(
            self.area_mark,
            command=lambda : self.navigate_text_search_matches(1),
            style='Icon.TButton',
            padding=2,
        )
        self.text_search_next_button.pack(side='right',padx=2,pady=2)

        self.text_search_info_var=StringVar()
        self.text_search_info_var.set('-/-')
        self.text_search_info_label=Label(self.area_mark, textvariable=self.text_search_info_var, width=8,relief='groove',bd=2,bg=self.bg_color)
        self.text_search_info_label.pack(side='right', anchor='w',padx=2,pady=5,expand=1,fill='both')

        self.text_search_prev_button=Button(
            self.area_mark,
            command=lambda : self.navigate_text_search_matches(-1),
            style='Icon.TButton',
            padding=2,
        )
        self.text_search_prev_button.pack(side='right',padx=2,pady=2)

        self.text_search_case_sensitive_var=BooleanVar()
        self.text_search_case_sensitive_checkbutton=Checkbutton(self.area_mark,text='C.S.',variable=self.text_search_case_sensitive_var, command=lambda : self.update_text_search_matches() )
        self.text_search_case_sensitive_checkbutton.pack(side='right', anchor='e',padx=5,pady=5,expand='yes', fill='both')

        self.text_search_var=StringVar()
        self.text_search_entry=Entry(self.area_mark, textvariable=self.text_search_var, width=22)
        self.text_search_entry.pack(side='right', anchor='w',padx=2,pady=5,fill='both')

        self.widget.bind('<KeyPress>',self.key_press)
        # The text widget is disabled while displaying its contents, so it may
        # not own keyboard focus even when text is selected with the mouse.
        # Handle copy on the dialog as well as on the text widget.
        self.widget.bind('<Control-c>',self.copy_text_selection)
        self.widget.bind('<Control-Insert>',self.copy_text_selection)
        self.widget.bind('<F3>', self.key_press_f3)
        self.widget.bind('<Shift-F3>', self.key_press_Shift_f3)

        self.text_search_pool=[]
        self.text_search_pool_index=0

        self.text_search_label=Label(self.area_mark)
        self.text_search_label.pack(side='right', anchor='e',padx=5,pady=5,expand='yes', fill='both')

        try:
            self.text_search_label.configure(text='Mark:',compound='left')
        except Exception as e:
            print(e)

        #wypelniacz
        Label(self.area_dummy, width=22,bg=self.bg_color).pack(side='right', anchor='e',padx=5,pady=5)
        Label(self.area_dummy, width=8,bg=self.bg_color).pack(side='right', anchor='e',padx=5,pady=5)

        self.focus=self.cancel_button

    def key_press_f3(self,event):
        self.navigate_text_search_matches(1)
        self.text.focus_set()
        return 'break'

    def key_press_Shift_f3(self,event):
        self.navigate_text_search_matches(-1)
        self.text.focus_set()
        return 'break'

    def copy_text_selection(self,event=None):
        try:
            selection=self.text.get('sel.first','sel.last')
        except TclError:
            return 'break'

        self.clip_copy(selection)
        return 'break'

    def key_press(self,event):
        #print('key_press dialogs')

        if event.state & 0x4:
            return

        key=event.keysym

        if key not in ("F3",'Up','Down','Next','Prior','Home','End','Delete','BackSpace'):
            if event.widget!=self.text_search_entry:
                self.text_search_var.set(self.text_search_var.get() + event.char)
                self.text_search_entry.icursor('end')

            self.text_search_entry.focus_set()
            self.update_text_search_matches(event)
        elif key in ('Delete','BackSpace'):
            self.update_text_search_matches(event)
        elif key == 'Home':
            self.text.see('0.0')
        elif key == 'End':
            self.text.see('end')

    def navigate_text_search_matches(self,mod):
        text_search_pool_len = len(self.text_search_pool)
        self_text = self.text
        self.text.tag_remove("found_sel", "1.0", 'end')
        self.text.tag_remove("found", "1.0", 'end')

        if text_search_pool_len:
            self.text_search_pool_index += mod
            self.text_search_pool_index %= text_search_pool_len
            start_index, end_index = self.text_search_pool[self.text_search_pool_index]

            self_text.see(start_index)

            self.text_search_info_var.set(f'{self.text_search_pool_index+1}/{text_search_pool_len}')

            _ = [self.text.tag_add("found", si, ei) for si, ei in self.text_search_pool]

            self.text.tag_remove("found", start_index, end_index)
            self_text.tag_add("found_sel", start_index, end_index)
        else:
            self.text_search_info_var.set('-/-')

    def update_text_search_matches(self,event=None):
        search_str = self.text_search_var.get()
        self_text = self.text
        self_text_search = self_text.search
        self_text_tag_add = self_text.tag_add

        text_search_pool = self.text_search_pool=[]
        self.text_search_pool_index=0

        self.text_search_pool_index=-1
        if search_str:
            start_index = "1.0"
            len_search_str = len(search_str)

            while True:
                start_index = self_text_search(search_str, start_index, 'end',nocase=0 if self.text_search_case_sensitive_var.get() else 1)
                if not start_index:
                    break
                end_index = f"{start_index}+{len_search_str}c"
                self_text_tag_add("found", start_index, end_index)
                text_search_pool.append( (start_index,end_index) )

                start_index = end_index

        self.navigate_text_search_matches(1)

    def clip_copy_message(self):
        try:
            copied_text=self.text.get('sel.first','sel.last')
        except TclError:
            copied_text=self.text.get('1.0','end-1c')
        self.clip_copy(copied_text)
        messagebox.showinfo(
            self.copy_message_title,
            self.copy_message_text,
            parent=self.widget,
        )

    def set_content(self,title='',message='',uplabel_text=''):
        self.widget.title(title)

        if uplabel_text:
            self.uplabel.grid(row=0,column=0,sticky='we')
            self.uplabel.configure(text=uplabel_text)
        else:
            self.uplabel.grid_remove()

        self.message = message

        self_text = self.text
        self_text.configure(state='normal')
        self_text.delete('1.0', 'end')
        self_text.insert('end',message)
        self_text.configure(state='disabled')

        self.copy_button.configure(state='normal')
        self.text_search_var.set('')
        self.update_text_search_matches()
        self.focus = self_text

    def show(self,title='',message='',uplabel_text='',wait=True):
        self.set_content(title,message,uplabel_text)
        super().show(wait)

class TextDialogQuestion(_DialogOkAction, TextDialogInfo):
    def __init__(self,parent,icon,bg_color,pre_show=None,post_close=None,min_width=800,min_height=400,image=''):
        super().__init__(parent,icon,bg_color,pre_show,post_close,min_width,min_height)

        self.cancel_button.configure(text='Cancel')
        self.cancel_button.pack(side='left', anchor='n',padx=5,pady=5)

        self.ok_button=Button(self.area_buttons, text='OK', width=14, command=self.ok,image=image, compound='left' )
        self.ok_button.pack(side='right', anchor='n',padx=5,pady=5,fill='both')

        self.focus=self.cancel_button

    def show(self,title='',message='',uplabel_text=''):
        super().show(title,message,uplabel_text)

class EntryDialogQuestion(_InputDialogOkAction, LabelDialog):
    def __init__(self,parent,icon,bg_color,pre_show=None,post_close=None,min_width=400,min_height=120):
        super().__init__(parent,icon,bg_color,pre_show,post_close,min_width,min_height)

        self.cancel_button.configure(text='Cancel')

        self.entry_val=StringVar()

        self.entry = Entry(self.area_main, textvariable=self.entry_val,justify='left')
        self.entry.grid(row=2,column=0,padx=5,pady=5,sticky="wens")

        self.button_ok = Button(self.area_buttons, text='OK', width=14, command=self.ok )
        self.button_ok.pack(side='left', anchor='n',padx=5,pady=5)

        self.cancel_button.pack(side='right')

        self.focus=self.entry

    def show(self,title='',message='',initial=''):
        self.entry_val.set(initial)
        self.entry.selection_range(0, 'end')

        self.res_str=''
        super().show(title,message)

class ComboboxDialogQuestion(_InputDialogOkAction, LabelDialog):
    def __init__(self,parent,icon,bg_color,pre_show=None,post_close=None,min_width=400,min_height=120):
        super().__init__(parent,icon,bg_color,pre_show,post_close,min_width,min_height)

        self.cancel_button.configure(text='Cancel')

        self.entry_val=StringVar()

        self.combobox = Combobox(self.area_main, textvariable=self.entry_val,justify='left',state='readonly')
        self.combobox.grid(row=2,column=0,padx=5,pady=5,sticky="wens")

        self.button_ok = Button(self.area_buttons, text='OK', width=14, command=self.ok )
        self.button_ok.pack(side='left', anchor='n',padx=5,pady=5)

        self.cancel_button.pack(side='right')

        self.focus=self.combobox

    def show(self,title='',message='',initial=''):
        self.entry_val.set(initial)
        self.combobox.selection_range(0, 'end')

        self.res_str=''
        super().show(title,message)


class SFrame(Frame):
    def __init__(self, parent,bg,width=200,height=100):
        super().__init__(parent,bg=bg)

        self.windows = bool(os_name=='nt')

        self.canvas = Canvas(self, bd=0, bg=bg,highlightcolor=bg,width=width,height=height,relief='flat')
        self.f = Frame(self.canvas, bg=bg,takefocus=False)
        self.vsb = Scrollbar(self, orient="vertical", command=self.yview)
        self.canvas.configure(yscrollcommand=self.yscrollcommand)
        self.canvas.configure(highlightthickness=0,takefocus=False)

        self.vsb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True,padx=4)
        self.canvas_window = self.canvas.create_window((0,0), window=self.f, anchor="nw")

        self.f.bind("<Configure>", self.frame_conf)
        self.canvas.bind("<Configure>", self.canv_conf)

        self.f.bind('<Enter>', self.on_enter)
        self.f.bind('<Leave>', self.on_leave)

        self.frame_conf(None)

    def yscrollcommand(self,v1,v2):
        if v1=='0.0' and v2=='1.0':
            self.vsb.pack_forget()
        else:
            self.vsb.set(v1,v2)
            self.vsb.pack(side="right", fill="y")

    def yview(self,*args,**kwargs):
        self.canvas.yview(*args,**kwargs)

    def frame(self):
        return self.f

    def frame_conf(self, event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def canv_conf(self, event):
        self.canvas.itemconfig(self.canvas_window, width = event.width)
        self.canvas.update_idletasks()

    def wheel(self, event):
        if self.windows:
            self.canvas.yview_scroll(int(-1 * (event.delta/120)), "units")
        else:
            if event.num == 4:
                self.canvas.yview_scroll( -1, "units" )
            elif event.num == 5:
                self.canvas.yview_scroll( 1, "units" )

    def on_enter(self, event):
        if self.windows:
           self.canvas.bind_all("<MouseWheel>", self.wheel)
        else:
            self.canvas.bind_all("<Button-4>", self.wheel)
            self.canvas.bind_all("<Button-5>", self.wheel)

    def on_leave(self, event):
        if self.windows:
            self.canvas.unbind_all("<MouseWheel>")
        else:
            self.canvas.unbind_all("<Button-4>")
            self.canvas.unbind_all("<Button-5>")
