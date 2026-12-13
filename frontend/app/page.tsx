'use client';
import {useEffect,useRef,useState} from 'react';
import MathResponse from './MathResponse';
import Icon from './WorkspaceIcon';
import StemLab, {LABS} from './StemLab';
import {labForTopic} from './lab-math.mjs';
import type {LabId} from './lab-math.mjs';
type Subject='Physics'|'Mathematics';
type Mode='teach'|'guide'|'test';
type Curriculum={document:string;printed_pages:number[];pdf_pages:number[];learning_goal:string;activity:string;assessment:string;scope:string;planner_topic:number};
type Lesson={retrieval_method?:string;id:string;subject:Subject;level:string;topic:string;text:string;source:string;reviewed:boolean;term?:number;curriculum?:Curriculum};
function sourceLabel(l:Lesson){return l.curriculum?`${l.curriculum.document}, printed p. ${l.curriculum.printed_pages.join('–')} · PDF p. ${l.curriculum.pdf_pages.join('–')}`:'Original prototype note · no syllabus mapping'}
type Health={model:string;model_ready:boolean;inference:string;retrieval:string;sunbird_enabled:boolean;embedding_index?:string;local_translation_ready?:boolean};
type Answer={answer:string;sources:Lesson[];status:string;tool?:string;model:string|null;elapsed_ms:number;tokens_per_second:number|null};
type Turn={question:string;response:Answer};
type ChatHistory=Record<Subject,Turn[]>;
const emptyHistory:ChatHistory={Physics:[],Mathematics:[]};
const historyKey='walimu-edge-chat-v02';
const themes = [
 {id:'canopy',label:'Canopy',color:'#137451',description:'Forest green / golden amber'},
 {id:'ocean',label:'Ocean',color:'#2859b8',description:'Cobalt blue / aqua'},
 {id:'sunrise',label:'Sunrise',color:'#b84735',description:'Terracotta / warm gold'},
] as const;
type Theme=typeof themes[number]['id'];
const themeKey='walimu-edge-appearance-v1';
const examples:Record<Subject,string[]>={Physics:['Why does a ship float?','What is density?','What is the difference between mass and weight?'],Mathematics:['How do I add fractions?','What is 25% of 80?','How do I solve 2x + 3 = 11?']};
async function api<T>(path:string,body?:unknown):Promise<T>{const r=await fetch('/api/'+path,body===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});let data;try{data=await r.json()}catch{throw new Error('Local server returned an invalid response (HTTP '+r.status+'). Check that FastAPI is running on port 8000.')}if(!r.ok)throw new Error(typeof data.detail==='string'?data.detail:'Request failed (HTTP '+r.status+'). Check the input.');return data as T;}
type StreamEvent = {type:'start'} | {type:'delta';text:string} | {type:'done';response:Answer} | {type:'error';message:string};
async function streamAnswer(body:unknown, signal:AbortSignal, onDelta:(text:string)=>void):Promise<Answer>{
 const r=await fetch('http://127.0.0.1:8000/ask/stream',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal,cache:'no-store'});
 if(!r.ok||!r.body)throw new Error('Local streaming endpoint unavailable (HTTP '+r.status+'). Restart the updated backend.');
 const reader=r.body.getReader(), decoder=new TextDecoder();let buffer='';let result:Answer|undefined;
 function handle(line:string){if(!line.trim())return;const event=JSON.parse(line) as StreamEvent;if(event.type==='delta')onDelta(event.text);else if(event.type==='done')result=event.response;else if(event.type==='error')throw new Error(event.message);}
 try{while(true){const {done,value}=await reader.read();buffer+=decoder.decode(value,{stream:!done});const lines=buffer.split('\n');buffer=lines.pop()??'';for(const line of lines)handle(line);if(done){handle(buffer);break;}}if(!result)throw new Error('Response interrupted before completion. Please retry.');return result;}
 finally{try{await reader.cancel()}catch{}reader.releaseLock();}
}
export default function Home(){
 const [health,setHealth]=useState<Health|null>(null),[lessons,setLessons]=useState<Lesson[]>([]),[subject,setSubject]=useState<Subject>('Physics'),[mode,setMode]=useState<Mode>('teach'),[question,setQuestion]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState(''),[tab,setTab]=useState<'tutor'|'library'|'lab'>('tutor');
 const [history,setHistory]=useState<ChatHistory>(emptyHistory),[historyReady,setHistoryReady]=useState(false),[copyNotice,setCopyNotice]=useState(''),[pending,setPending]=useState('');
 const [libraryTerm,setLibraryTerm]=useState<number>(0);
 const [librarySubject,setLibrarySubject]=useState<'All'|Subject>('All'),[libraryQuery,setLibraryQuery]=useState('');
 const [collapsed,setCollapsed]=useState(false),[showLanguage,setShowLanguage]=useState(false);
 const [theme,setTheme]=useState<Theme>('canopy');
 useEffect(()=>{try{const saved=localStorage.getItem(themeKey);const match=themes.find(t=>t.id===saved);if(match)setTheme(match.id)}catch{}},[]);
 function chooseTheme(next:Theme){setTheme(next);try{localStorage.setItem(themeKey,next)}catch{}}
 const conversationRef=useRef<HTMLDivElement>(null);
 const followEnd=useRef(true);
 const [draft,setDraft]=useState(''),[stopped,setStopped]=useState(false);
 const activeRequest=useRef<AbortController|null>(null);
 const turns=history[subject],last=turns.at(-1),answer=last?.response??null;
 const [provider,setProvider]=useState<'local'|'sunbird'>('local'),[inputNotice,setInputNotice]=useState('');
 const [translation,setTranslation]=useState(''),[translationError,setTranslationError]=useState(''),[translating,setTranslating]=useState(false);
 const [selectedLab,setSelectedLab]=useState<LabId>('density');
 const visibleLessons=lessons.filter(l=>(!libraryTerm||l.term===libraryTerm)&&(librarySubject==='All'||l.subject===librarySubject)&&`${l.topic} ${l.text} ${l.subject}`.toLowerCase().includes(libraryQuery.trim().toLowerCase()));
 const recommendedLab=answer?.sources[0]?labForTopic(answer.sources[0].id):null;
 function changeSubject(s:Subject){if(busy||translating||s===subject)return;followEnd.current=true;setSubject(s);setInputNotice('');setDraft('');setPending('');setStopped(false);setCopyNotice('');setQuestion('');setError('');setTranslation('');setTranslationError('')}
 function openLab(id:LabId){setSelectedLab(id);setTab('lab')}
 function askFromLab(nextSubject:Subject,text:string){if(busy||translating)return;setSubject(nextSubject);setQuestion(text);setMode('teach');setPending('');setDraft('');setStopped(false);setError('');setTranslation('');setTranslationError('');setInputNotice('');setCopyNotice('');setTab('tutor')}
 async function refresh(){try{setHealth(await api<Health>('health'));}catch{setHealth(null)}try{setLessons(await api<Lesson[]>('lessons'))}catch{setLessons([])}}
 useEffect(()=>{void refresh();try{const stored=localStorage.getItem(historyKey);if(stored){const parsed=JSON.parse(stored);if(Array.isArray(parsed.Physics)&&Array.isArray(parsed.Mathematics))setHistory(parsed)}}catch{}finally{setHistoryReady(true)}},[]);
 useEffect(()=>{if(historyReady){try{localStorage.setItem(historyKey,JSON.stringify(history))}catch{}}},[history,historyReady]);
 useEffect(()=>{const el=conversationRef.current;if(el&&followEnd.current)el.scrollTop=el.scrollHeight},[tab,subject,history,draft,pending,error,translation]);
 async function send(text:string,regenerate=false){
  if(activeRequest.current||busy||translating||text.trim().length<2)return;
  const current=subject, prior=regenerate?turns.slice(0,-1):turns, controller=new AbortController();
  followEnd.current=true;activeRequest.current=controller;setPending(text.trim());setInputNotice('');setDraft('');setStopped(false);setBusy(true);setError('');setTranslation('');setTranslationError('');setCopyNotice('');
  try{const response=await streamAnswer({subject:current,level:'S1',mode,question:text.trim(),history:prior.filter(t=>['generated_locally','computed_locally'].includes(t.response.status)).slice(-2).map(t=>({question:t.question,answer:t.response.answer.slice(0,2000)}))},controller.signal,token=>setDraft(d=>d+token));
   if(!controller.signal.aborted){setHistory(h=>({...h,[current]:[...prior,{question:text.trim(),response}].slice(-30)}));setQuestion('');setDraft('');setPending('');}else setStopped(true);
  }catch(e){if(controller.signal.aborted){setStopped(true);setQuestion(text.trim())}else{setError(e instanceof Error?e.message:'Unable to reach local server.');setDraft('');setPending('')}}
  finally{activeRequest.current=null;setBusy(false)}
 }
 function stop(){activeRequest.current?.abort()}
 function ask(e:React.FormEvent){e.preventDefault();void send(question)}
 function newChat(){if(busy||translating)return;setInputNotice('');if(turns.length&&!window.confirm('Clear this subject’s local conversation?'))return;setHistory(h=>({...h,[subject]:[]}));setDraft('');setPending('');setStopped(false);setQuestion('');setError('');setTranslation('');setTranslationError('');setCopyNotice('')}
 async function copyAnswer(){if(!answer)return;try{await navigator.clipboard.writeText(answer.answer);setCopyNotice('Copied')}catch{setCopyNotice('Copy unavailable; select the answer text manually.')}}
 async function translateText(direction:'input'|'answer'){
  if(busy||translating)return;
  setShowLanguage(true);
  const text=direction==='input'?question:answer?.answer;
  if(!text?.trim())return;
  if(provider==='sunbird'&&!window.confirm('Send this text to Sunbird AI online? Avoid personal information.'))return;
  setTranslating(true);setTranslationError('');setInputNotice('');
  try{const r=await api<{text:string;mode:string}>('language/translate',{text,source:direction==='input'?'lug':'eng',target:direction==='input'?'eng':'lug',provider,consent:provider==='sunbird'});
   if(direction==='input'){if(r.text.length>600)throw new Error('Translated question is too long. Use a shorter question.');setQuestion(r.text);setInputNotice('Translated to English. Check the meaning before asking Walimo.');}
   else setTranslation(r.text);
  }catch(e){setTranslationError(e instanceof Error?e.message:'Translation unavailable.');}finally{setTranslating(false)}
 }


 const languageReady=provider==='local'?health?.local_translation_ready:health?.sunbird_enabled;
 const navItems=[['tutor','chat','Ask Walimo'],['library','book','Lesson library'],['lab','lab','STEM laboratory']] as const;
 return <div className={'shell'+(collapsed?' rail-collapsed':'')} data-theme={theme}>
  <aside className="sidebar">
   <div className="brand-row"><div className="brand"><div className="mark">W<span>.</span></div><div className="brand-text">walimu<span>ACADEMY / EDGE</span></div></div><button type="button" className="icon-button rail-toggle" aria-label={collapsed?'Expand navigation':'Collapse navigation'} aria-expanded={!collapsed} onClick={()=>setCollapsed(v=>!v)}><Icon name="panel"/></button></div>
   <div className="sidebar-content"><p className="navlabel">YOUR CLASSROOM</p><nav aria-label="Classroom navigation">{navItems.map(([id,icon,label])=><button key={id} title={label} aria-current={tab===id?'page':undefined} aria-label={label} onClick={()=>{followEnd.current=true;setTab(id)}} className={tab===id?'active':''}><Icon name={icon}/><span>{label}</span></button>)}</nav>
   <div className="sidebar-study"><p className="navlabel">SUBJECTS</p>{(['Physics','Mathematics'] as const).map(s=><button key={s} title={s} aria-label={`Open ${s} tutor`} aria-pressed={subject===s&&tab==='tutor'} disabled={busy||translating} className={'subject-link '+(subject===s&&tab==='tutor'?'is-current':'')} onClick={()=>{changeSubject(s);setTab('tutor')}}><Icon name={s==='Physics'?'physics':'math'}/><span>{s}<small>{history[s].length?`${history[s].length} saved exchanges`:'Senior One'}</small></span></button>)}</div></div>
   <div className="asidefoot"><div className="device-mark"><Icon name="cpu"/></div><div className="aside-copy"><b>Learning, locally.</b><small>Core AI stays on this device.</small><span className="version-label">EDGE / v0.7b</span></div></div>
  </aside>
  <main className="main-workspace">
   <header className="topbar"><div className="breadcrumb">Classroom <span>/</span> <b>{tab==='tutor'?'Ask Walimo':tab==='library'?'Lesson library':'STEM laboratory'}</b></div><div className="topbar-actions"><div className="theme-switch" role="group" aria-label="Appearance theme"><span className="theme-label">Theme</span>{themes.map(t=><button type="button" key={t.id} aria-label={`${t.label} theme`} title={`${t.label} — ${t.description}`} aria-pressed={theme===t.id} onClick={()=>chooseTheme(t.id)} className={'theme-option '+(theme===t.id?'theme-active':'')}><span className={'theme-swatch swatch-'+t.id}/><span className="theme-name">{t.label}</span>{theme===t.id&&<Icon name="check" width="14" height="14"/>}</button>)}</div><button className="status" onClick={()=>void refresh()} title="Refresh local service status"><span className={'dot '+(health?.model_ready?'':'amber')}/>{health?.model_ready?'Local AI ready':health?'Model not ready':'Backend unavailable'}<Icon name="refresh" width="15" height="15"/></button></div></header>
   <div className="workspace-content">
   {tab==='tutor'&&<>
    <div className="page-heading tutor-heading"><div><span className="eyebrow">SENIOR ONE <span className="heading-divider">/</span> STEM</span><h1>Ask Walimo<span className="heading-period">.</span></h1><p>Explore the world, one question at a time.</p></div><svg className="heading-art" viewBox="0 0 300 118" fill="none" aria-hidden="true"><circle cx="190" cy="58" r="37"/><ellipse cx="190" cy="58" rx="80" ry="24" transform="rotate(-24 190 58)"/><ellipse cx="190" cy="58" rx="80" ry="24" transform="rotate(44 190 58)"/><circle cx="190" cy="58" r="6" className="art-fill"/><circle cx="260" cy="25" r="5" className="art-fill"/><path d="M18 34h18m-9-9v18M95 92h12m-6-6v12M279 88h10m-5-5v10"/></svg><button type="button" className="secondary new-chat" disabled={busy||translating||!historyReady} onClick={newChat}><Icon name="plus"/> New chat</button></div>
    <div className="tutor-grid"><section className="card tutor" aria-label="AI tutor">
     <div className="tutor-toolbar"><div className="subjectrow" aria-label="Choose subject">{(['Physics','Mathematics'] as const).map(s=><button key={s} aria-pressed={subject===s} disabled={busy||translating} className={'subject '+(subject===s?'chosen':'')} onClick={()=>changeSubject(s)}><Icon name={s==='Physics'?'physics':'math'}/><b>{s}</b></button>)}</div><div className="modes mode-switch" aria-label="Tutoring mode">{(['teach','guide','test'] as const).map(m=><button key={m} aria-pressed={mode===m} disabled={busy||translating} className={mode===m?'selected':''} onClick={()=>setMode(m)}>{m==='teach'?'Teach me':m==='guide'?'Guide me':'Test me'}</button>)}</div></div>
     <div className="conversation" ref={conversationRef} onScroll={e=>{const el=e.currentTarget;followEnd.current=el.scrollHeight-el.scrollTop-el.clientHeight<100}} aria-live="polite">
      {turns.slice(0,-1).map((t,i)=><div key={i} className="past-turn"><div className="user-message">{t.question}</div><div className="assistant-label"><span className="avatar">W</span><b>Walimo</b></div><MathResponse text={t.response.answer}/>{t.response.sources.length>0&&<small>Local notes: {t.response.sources.map(s=>s.id).join(', ')}</small>}</div>)}
      {last&&<div className="user-message">{last.question}</div>}
      {answer?<><div className="assistant-label"><span className="avatar">W</span><b>Walimo</b><small>{answer.status==='computed_locally'?'Local calculation':answer.model?'Local AI':'Tutor'}</small></div>
       {answer.status==='computed_locally'&&<div className="computed-note"><Icon name="check" width="16" height="16"/> Calculated locally · {answer.tool?.replaceAll('_',' ')} (not AI-generated)</div>}
       <MathResponse text={answer.answer}/><div className="answer-actions"><button className="quiet-action" onClick={()=>void copyAnswer()}><Icon name="copy"/> Copy</button><button className="quiet-action" disabled={busy||translating} onClick={()=>last&&void send(last.question,true)}><Icon name="refresh"/> Regenerate</button><button className="quiet-action" disabled={busy||translating||!languageReady} onClick={()=>void translateText('answer')}><Icon name="language"/> Luganda</button><small aria-live="polite">{copyNotice}</small></div>
       {answer.sources.length>0&&<details className="sources"><summary>Curriculum references <span>{answer.sources.length} notes{answer.sources[0]?.retrieval_method?` · ${answer.sources[0].retrieval_method}`:''}</span></summary>{answer.sources.map(s=><div key={s.id}><b>{s.topic}</b><small>{s.id} · {sourceLabel(s)} · {s.reviewed?'Reviewed':'Review pending'}</small></div>)}</details>}
       {recommendedLab&&<div className="lab-suggestion"><div className="feature-icon"><Icon name="lab"/></div><div><b>Try it yourself</b><small>{LABS[recommendedLab].name}</small></div><button type="button" className="secondary" disabled={busy||translating} onClick={()=>openLab(recommendedLab)}>Open lab <Icon name="arrow"/></button></div>}
       {answer.model&&<small className="answer-metrics">{answer.model} · {(answer.elapsed_ms/1000).toFixed(1)} s · {answer.tokens_per_second??'—'} tokens/s</small>}
       {translation&&<section className="translated-answer" lang="lg"><div className="assistant-label"><Icon name="language"/><b>Luganda</b></div><MathResponse text={translation}/><small>Machine translation · check against the original English.</small></section>}
      </>:!busy&&!stopped&&<div className="welcome"><div className="welcome-top"><div className="welcome-mark">W<span>.</span></div><span className="eyebrow">YOUR LEARNING COMPANION</span></div><h2>What are we discovering today?</h2><p>Ask a question, explore a concept or work through a problem at your own pace.</p><div className="examples">{examples[subject].map((x,i)=><button key={x} disabled={busy||translating} onClick={()=>setQuestion(x)}><span className="example-index">0{i+1}</span><span>{x}</span><Icon name="arrow"/></button>)}</div></div>}
      {(busy||stopped)&&<><div className="user-message">{pending}</div><div className="assistant-label"><span className="avatar">W</span><b>Walimo</b></div>{draft?<p className="response">{draft}{busy&&<span className="stream-cursor" aria-hidden="true">▍</span>}</p>:busy&&<p className="muted">Preparing a local answer…</p>}{stopped&&<p className="muted">Generation stopped. Partial answer was not saved. You can retry the question.</p>}</>}{error&&<p className="error" role="alert">{error}</p>}
     </div>
     <div className="composer-area"><form onSubmit={ask} className="composer"><textarea aria-label="Your question" maxLength={600} placeholder="Ask a question about your subject…" value={question} onChange={e=>setQuestion(e.target.value)} disabled={busy||translating} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();if(historyReady)void send(question)}}}/><div className="composer-actions"><button type="button" className="quiet-action" aria-expanded={showLanguage} onClick={()=>setShowLanguage(v=>!v)}><Icon name="language"/> English / Luganda <Icon name="chevron" width="14" height="14"/></button><span className="composer-count">{question.length}/600</span>{busy?<button type="button" className="secondary stop" onClick={stop}>■ Stop</button>:<button className="primary send-button" aria-label="Ask Walimo" disabled={!historyReady||translating||question.trim().length<2}>Ask <Icon name="send"/></button>}</div></form>
     {showLanguage&&<section className="language" aria-label="Translation options"><div className="language-heading"><b>Translate between English and Luganda</b><button type="button" className="quiet-action" onClick={()=>setShowLanguage(false)}>Close</button></div><div className="modes">{(['local','sunbird'] as const).map(p=><button key={p} type="button" disabled={busy||translating} aria-pressed={provider===p} className={provider===p?'selected':''} onClick={()=>{setProvider(p);setTranslation('');setTranslationError('')}}>{p==='local'?'Offline translation':'Sunbird · online'}</button>)}</div><small>{provider==='local'?(health?.local_translation_ready?'Local translation model detected':'Local model not detected · install walimu-luganda and refresh status'):(health?.sunbird_enabled?'Sunbird configured · sends text online':'Sunbird token not configured')}</small><div className="answer-actions"><button type="button" disabled={busy||translating||!question.trim()||!languageReady} onClick={()=>void translateText('input')}>Translate typed Luganda → English</button><button type="button" disabled={busy||translating||!answer||!languageReady} onClick={()=>void translateText('answer')}>Explain answer in Luganda</button></div></section>}
     {translating&&<p className="muted" role="status">Translating…</p>}{inputNotice&&<p className="muted" role="status">{inputNotice}</p>}{translationError&&<p className="error" role="alert">{translationError}</p>}
     <div className="disclaimer">AI can make mistakes. Original teaching notes mapped to NCDC topics; teacher review pending.</div></div>
    </section><section className="study-panel" aria-label="Learning tools"><div className="study-card mode-feature" data-mode={mode}><div className="mode-feature-top"><span className="eyebrow">LEARNING MODE</span><div className="feature-icon"><Icon name={mode==='teach'?'book':mode==='guide'?'chat':'check'}/></div></div><h3>{mode==='teach'?'Learn a concept':mode==='guide'?'Work it out': 'Check your understanding'}</h3><p>{mode==='teach'?'Get a clear explanation and a worked example.':mode==='guide'?'Build your answer with hints, one step at a time.':'Practice with a question before revealing the answer.'}</p></div><div className="study-card resources"><span className="eyebrow">EXPLORE MORE</span><button className="resource-library" onClick={()=>setTab('library')}><div className="feature-icon"><Icon name="book"/></div><span><b>Lesson library</b><small>{lessons.length?`${lessons.length} local topics`:'Local topic notes'}</small></span><Icon name="arrow"/></button><button className="resource-lab" onClick={()=>setTab('lab')}><div className="feature-icon"><Icon name="lab"/></div><span><b>STEM laboratory</b><small>4 interactive experiments</small></span><Icon name="arrow"/></button></div><details className="study-card system-card"><summary><Icon name="cpu"/> Local intelligence <Icon name="chevron"/></summary><dl><dt>Backend</dt><dd>{health?'Reachable':'Unavailable'}</dd><dt>AI model</dt><dd>{health?.model??'Unknown'}</dd><dt>Retrieval</dt><dd>{health?.retrieval??'Unknown'}</dd><dt>Vector index</dt><dd>{health?.embedding_index??'Unknown'}</dd><dt>Offline translation</dt><dd>{health?.local_translation_ready?'Detected':'Not detected'}</dd></dl><button className="secondary" onClick={()=>void refresh()}><Icon name="refresh"/> Refresh status</button></details></section></div>
   </>}
   {tab==='library'&&<><div className="page-heading"><div><span className="eyebrow">SENIOR ONE / CURRICULUM</span><h1>Lesson library<span className="heading-period">.</span></h1><p>Explore the knowledge stored on this device.</p></div></div><div className="library-toolbar"><label className="search-field"><Icon name="search"/><input aria-label="Search lesson notes" placeholder="Search topics or concepts" value={libraryQuery} onChange={e=>setLibraryQuery(e.target.value)}/></label><div className="modes" aria-label="Filter by subject">{(['All','Physics','Mathematics'] as const).map(s=><button key={s} aria-pressed={librarySubject===s} className={librarySubject===s?'selected':''} onClick={()=>setLibrarySubject(s)}>{s==='All'?'All subjects':s}</button>)}</div><div className="modes" aria-label="Filter by term">{[0,1,2,3].map(t=><button key={t} aria-pressed={libraryTerm===t} className={libraryTerm===t?'selected':''} onClick={()=>setLibraryTerm(t)}>{t===0?'All terms':`Term ${t}`}</button>)}</div></div><p className="library-count">{visibleLessons.length} topics · Syllabus mapping, not official endorsement</p><div className="library">{visibleLessons.length===0&&<p>{lessons.length?'No matching topics. Try another search or filter.':'No local notes available. Check the backend.'}</p>}{visibleLessons.map(l=><article className="card lesson" data-subject={l.subject} key={l.id}><div className="lesson-top"><div className="feature-icon"><Icon name={l.subject==='Physics'?'physics':'math'}/></div><span className="eyebrow">{l.subject} / Term {l.term??'—'}</span></div><h2>{l.topic}</h2><p>{l.text}</p><small>{sourceLabel(l)} · {l.reviewed?'Reviewed':'Teacher review pending'}</small>{l.curriculum&&<details className="curriculum-details"><summary>Learning goals and activities</summary><p><b>Learning goal:</b> {l.curriculum.learning_goal}</p><p><b>Try it:</b> {l.curriculum.activity}</p><p><b>Check your understanding:</b> {l.curriculum.assessment}</p>{l.curriculum.scope&&<p><b>Scope note:</b> {l.curriculum.scope}</p>}</details>}<div className="lesson-actions"><button type="button" className="secondary" disabled={busy||translating} onClick={()=>askFromLab(l.subject,`Explain ${l.topic}.`)}>Ask Walimo <Icon name="arrow"/></button>{labForTopic(l.id)&&<button type="button" className="quiet-action" onClick={()=>{const id=labForTopic(l.id);if(id)openLab(id)}}>Open experiment <Icon name="arrow"/></button>}</div></article>)}</div></>}
   {tab==='lab'&&<><div className="page-heading"><div><span className="eyebrow">SENIOR ONE / EXPERIMENTS</span><h1>STEM laboratory<span className="heading-period">.</span></h1><p>Make a prediction. Change the variables. See what happens.</p></div><span className="local-badge"><span className="dot"/> Runs on this device</span></div><StemLab selected={selectedLab} select={setSelectedLab} ask={askFromLab} disabled={busy||translating}/></>}
   <footer><span>Walimu Academy · Quality education that doesn't discriminate.</span><span>v0.7b · Offline-first prototype</span></footer>
   </div>
  </main>
 </div>
}
