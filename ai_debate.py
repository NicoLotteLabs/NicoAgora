"""NicoLotte Labs AI Debate 0.4: a bounded two-machine experiment."""
import argparse,json,threading,time,queue,datetime,tkinter as tk
from tkinter import ttk,messagebox,filedialog
from pathlib import Path
from debate_core import generate,remote,request,public_text
from debate_voice import speak
BG='#111827'; PANEL='#1f2937'; FG='#e5e7eb'; BLUE='#7dd3fc'; VIOLET='#c4b5fd'
MODES={'Debat contradictoire':'debate','Recherche de consensus':'cooperation','Discussion libre':'free'}
class Debate:
    def __init__(self,root,share,model):
        self.root=root;self.share=share;self.model=model;self.events=queue.Queue();self.stop=threading.Event();self.active=False;self.session=0;self.history=[];self.data={};self.deadline=0
        root.title('AI Debate V0.4 | NicoLotte Labs');root.geometry('880x670');root.minsize(700,500);root.configure(bg=BG)
        style=ttk.Style(root);style.theme_use('clam');style.configure('TFrame',background=BG);style.configure('TLabel',background=BG,foreground=FG);style.configure('TButton',padding=7);style.configure('TCombobox',padding=4)
        head=ttk.Frame(root,padding=16);head.pack(fill='x')
        tk.Label(head,text='AI DEBATE',font=('Segoe UI',22,'bold'),bg=BG,fg=FG).pack(anchor='w')
        tk.Label(head,text='NIC OLOTTE LABS  /  EXPERIENCE MULTI-AGENTS'.replace('NIC O','NICO'),font=('Segoe UI',10),bg=BG,fg=BLUE).pack(anchor='w')
        tk.Label(head,text='CATHERINE  /  '+model+'       |       DAISY  /  qwen3:8b',font=('Segoe UI',11,'bold'),bg=BG,fg=VIOLET).pack(anchor='w',pady=(8,0))
        form=ttk.Frame(root,padding=(16,0,16,12));form.pack(fill='x')
        ttk.Label(form,text='Sujet public de l experience').pack(anchor='w')
        self.topic=tk.StringVar(value='Dieu existe-t-il ?')
        self.entry=ttk.Entry(form,textvariable=self.topic);self.entry.pack(fill='x',pady=5)
        row=ttk.Frame(form);row.pack(fill='x')
        self.duration=tk.StringVar(value='180');self.turns=tk.StringVar(value='10');self.mode=tk.StringVar(value='Debat contradictoire')
        for label,var,values,width in [('Duree (s)',self.duration,['60','180','300','600'],8),('Interventions max.',self.turns,['2','4','6','10','20'],8),('Mode',self.mode,list(MODES),27)]:
            col=ttk.Frame(row);col.pack(side='left',padx=(0,12));ttk.Label(col,text=label).pack(anchor='w');ttk.Combobox(col,textvariable=var,values=values,state='readonly',width=width).pack()
        slider=ttk.Frame(form);slider.pack(fill='x',pady=(8,0))
        self.contradiction=tk.IntVar(value=75)
        ttk.Label(slider,text='Intensite de contradiction (mode debat)').pack(side='left')
        ttk.Scale(slider,from_=0,to=100,variable=self.contradiction,orient='horizontal',command=lambda v:self.level.set(str(int(float(v)))+' / 100')).pack(side='left',fill='x',expand=True,padx=10)
        self.level=tk.StringVar(value='75 / 100');ttk.Label(slider,textvariable=self.level,width=10).pack(side='left')
        audio=ttk.Frame(form);audio.pack(fill='x',pady=(8,0))
        self.voice_c=tk.BooleanVar(value=False);self.voice_d=tk.BooleanVar(value=False)
        ttk.Checkbutton(audio,text='Voix Catherine (PC local)',variable=self.voice_c).pack(side='left',padx=(0,12))
        ttk.Checkbutton(audio,text='Voix Daisy (PC distant)',variable=self.voice_d).pack(side='left')
        bar=ttk.Frame(form);bar.pack(fill='x',pady=(12,0));self.startbtn=ttk.Button(bar,text='Demarrer',command=self.start);self.startbtn.pack(side='left')
        self.stopbtn=ttk.Button(bar,text='Arreter',command=self.finish,state='disabled');self.stopbtn.pack(side='left',padx=6)
        self.exportbtn=ttk.Button(bar,text='Exporter le debat',command=self.export,state='disabled');self.exportbtn.pack(side='left')
        self.status=tk.StringVar(value='Pret');ttk.Label(bar,textvariable=self.status).pack(side='right')
        body=ttk.Frame(root,padding=(16,0,16,10));body.pack(fill='both',expand=True)
        self.log=tk.Text(body,bg=PANEL,fg=FG,insertbackground=FG,wrap='word',font=('Segoe UI',12),padx=15,pady=12,relief='flat',state='disabled');scroll=ttk.Scrollbar(body,command=self.log.yview);self.log.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');self.log.pack(side='left',fill='both',expand=True)
        self.log.tag_configure('Catherine',foreground=BLUE,font=('Segoe UI',12,'bold'));self.log.tag_configure('Daisy',foreground=VIOLET,font=('Segoe UI',12,'bold'));self.log.tag_configure('system',foreground='#9ca3af')
        ttk.Label(root,text='Experimentation locale sans outils ni web. Les reponses peuvent etre inexactes.',padding=(16,0,16,12)).pack(anchor='w')
        root.protocol('WM_DELETE_WINDOW',self.close);root.after(100,self.poll)
    def write(self,text,tag=None):
        self.log.configure(state='normal');self.log.insert('end',text,tag or ());self.log.configure(state='disabled');self.log.see('end')
    def start(self):
        if self.active:return
        topic=self.topic.get().strip()
        if not topic or len(topic)>300 or not public_text(topic):messagebox.showerror('Sujet','Choisis un sujet public (300 caracteres maximum), sans information confidentielle.');return
        if not self.share.is_dir():messagebox.showerror('Daisy','Dossier de liaison indisponible.');return
        voice_c=self.voice_c.get();voice_d=self.voice_d.get();contradiction=int(self.contradiction.get())
        self.session+=1;sid=self.session;self.stop=threading.Event();stop=self.stop
        self.active=True;self.history=[];self.deadline=time.time()+int(self.duration.get());deadline=self.deadline
        self.data={'version':'0.4','started':datetime.datetime.now().isoformat(timespec='seconds'),'topic':topic,'mode':MODES[self.mode.get()],'contradiction':contradiction,'duration_seconds':int(self.duration.get()),'max_turns':int(self.turns.get()),'models':{'Catherine':self.model,'Daisy':'qwen3:8b'},'audio':{'Catherine':voice_c,'Daisy':voice_d}}
        self.log.configure(state='normal');self.log.delete('1.0','end');self.log.configure(state='disabled');self.write('SUJET : '+topic+'\n\n','system')
        self.startbtn.configure(state='disabled');self.stopbtn.configure(state='normal');self.exportbtn.configure(state='disabled')
        max_turns=self.data['max_turns']
        def work():
            h=[]
            try:
                for i in range(max_turns):
                    if stop.is_set() or time.time()>=deadline:break
                    speaker='Catherine' if i%2==0 else 'Daisy';self.events.put((sid,'thinking',speaker))
                    req=request(topic,mode,h,deadline,speak=(speaker=='Daisy' and voice_d),contradiction=contradiction)
                    def display(a):
                        if not stop.is_set() and time.time()<deadline:
                            self.events.put((sid,'answer',dict(a)))
                    if speaker=='Catherine':
                        a=generate(req,speaker,self.model,stop.is_set);display(a)
                        if voice_c and not stop.is_set():
                            self.events.put((sid,'thinking','Catherine - voix'))
                            a['speech']=speak(a['text'],speaker,deadline,stop.is_set)
                    else:
                        def remote_display(a):
                            display(a)
                            if voice_d:self.events.put((sid,'thinking','Daisy - voix'))
                        a=remote(req,self.share,stop.is_set,on_answer=remote_display)
                    if a.get('speech'):self.events.put((sid,'speech',(speaker,a['speech'])))
                    if stop.is_set() or time.time()>=deadline:break
                    h.append(a)
                self.events.put((sid,'done','Limite atteinte ou interventions terminees'))
            except Exception as e:self.events.put((sid,'done','Interrompu : '+type(e).__name__))
        mode=self.data['mode'];threading.Thread(target=work,daemon=True).start()
    def finish(self,reason='Arret manuel'):
        if not self.active:return
        self.stop.set();self.active=False;self.data['ended']=datetime.datetime.now().isoformat(timespec='seconds');self.data['reason']=reason
        self.startbtn.configure(state='normal');self.stopbtn.configure(state='disabled');self.exportbtn.configure(state='normal');self.status.set('Termine');self.write('\n'+reason+'\n','system')
    def poll(self):
        if self.active and time.time()>=self.deadline:self.finish('Duree maximale atteinte')
        while True:
            try:sid,k,v=self.events.get_nowait()
            except queue.Empty:break
            if sid!=self.session or not self.active:continue
            if k=='thinking':self.speaker=v
            elif k=='answer':
                self.history.append(v);self.write(v['speaker']+'  |  '+str(v['seconds'])+' s\n',v['speaker']);self.write(v['text']+'\n\n')
                if v.get('revised'):self.write('Reformulation automatique : repetition ou approbation detectee.\n\n','system')
                elif v.get('repetition_detected'):self.write('Aucun nouvel argument retenu apres controle.\n\n','system')
            elif k=='speech':
                if self.history and self.history[-1]['speaker']==v[0]:self.history[-1]['speech']=v[1]
                if v[1]=='unavailable':self.write('Voix indisponible sur '+v[0]+' ; poursuite en texte.\n','system')
            else:self.finish(v)
        if self.active:self.status.set(getattr(self,'speaker','Preparation')+'  |  '+str(max(0,int(self.deadline-time.time()+.999)))+' s  |  '+str(len(self.history))+' interventions')
        self.root.after(100,self.poll)
    def export(self):
        path=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('JSON','*.json'),('Texte','*.txt')],initialfile='AI-Debate-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
        if not path:return
        if path.lower().endswith('.txt'):
            text=self.data['topic']+'\n'+self.data['started']+'\n'+self.data.get('reason','')+'\n\n'+'\n\n'.join(x['speaker']+' ('+str(x['seconds'])+' s)\n'+x['text'] for x in self.history)
        else:text=json.dumps({**self.data,'interventions':self.history},ensure_ascii=False,indent=2)
        Path(path).write_text(text,encoding='utf-8');self.status.set('Export realise')
    def close(self):
        self.stop.set();self.root.destroy()
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--share',type=Path,required=True);parser.add_argument('--model',default='qwen3:1.7b');args=parser.parse_args()
    root=tk.Tk();Debate(root,args.share,args.model);root.mainloop()
if __name__=='__main__':main()
