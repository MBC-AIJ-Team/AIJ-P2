"use strict";
(() => {
 const audio = new Audio(); audio.preload = 'metadata';
 const groups = Array.from({length:11},(_,i)=> [`SCENE${String(i+1).padStart(2,'0')}`]);
 groups[1]=['SCENE02_A','SCENE02_B']; groups[9]=Array.from({length:5},(_,i)=>`SCENE10_0${i+1}`);
 const names = {'SCENE02_A':'영상 전','SCENE02_B':'영상 후','SCENE10_01':'01 대시보드','SCENE10_02':'02 아카이브','SCENE10_03':'03 탐사 분석','SCENE10_04':'04 AI 제작','SCENE10_05':'05 팩트체크'};
 let track='', message=''; const panels=[];
 const fmt = n => Number.isFinite(n)?`${Math.floor(n/60)}:${String(Math.floor(n%60)).padStart(2,'0')}`:'--:--';
 function refresh(){for(const u of panels){u.play.textContent=audio.paused?'▶ 음성':'Ⅱ 정지';u.play.disabled=!track;u.reset.disabled=!track;u.time.textContent=message || `${fmt(audio.currentTime)} / ${fmt(audio.duration)}`;}}
 function select(name){if(track===name)return; audio.pause(); track=name; message=''; audio.src=`assets/audio/${name}.mp3`; for(const u of panels)u.select.value=name;refresh();}
 function toggle(){if(!track)return;if(!audio.paused){audio.pause();return;}if(!clip.paused)clip.pause(); if(audio.ended)audio.currentTime=0;message='';audio.play().catch(()=>{message='음성 재생 실패';refresh();});}
 function reset(){audio.pause();audio.currentTime=0;message='';refresh();}
 function panel(id){const root=byId(id),sel=node('select'),play=node('button','▶ 음성'),restart=node('button','↺'),time=node('span');sel.setAttribute('aria-label','음성 구간 선택');play.type=restart.type='button';restart.title='음성 처음으로';restart.setAttribute('aria-label','음성 처음으로');time.className='tts-time'; root.append(sel,play,restart,time);const u={select:sel,play,reset:restart,time}; panels.push(u); sel.addEventListener('change',()=>select(sel.value));play.addEventListener('click',toggle);restart.addEventListener('click',reset);}
 panel('tts-main');panel('tts-demo');
 function configure(){for(const u of panels){u.select.replaceChildren(...groups[current].map(n=>{const o=node('option',names[n]||n);o.value=n;return o;}));}select(groups[current][0]);}
 const originalGo=go;go=function(index,...args){const before=current;originalGo(index,...args);if(before!==current){configure();}};
 // SCENE10 narration advances independently of the demonstration menu.
 audio.addEventListener('ended',()=>{
   if(current!==9)return;
   const index=groups[9].indexOf(track);
   if(index>=0 && index<groups[9].length-1){select(groups[9][index+1]);}
   else if(index===groups[9].length-1){message='시연 음성 완료';refresh();}
 });
 byId('replay').addEventListener('close',()=>audio.pause());
 clip.addEventListener('play',()=>audio.pause());
 // After the complete clip, cue the second narration; playback remains manual.
 clip.addEventListener('ended',()=>{if(current===1)select('SCENE02_B');});
 for(const event of ['play','pause','ended','timeupdate','loadedmetadata','durationchange'])audio.addEventListener(event,refresh);
 audio.addEventListener('error',()=>{message='음성 파일 오류';refresh();});
 document.addEventListener('keydown',e=>{if(e.repeat||e.ctrlKey||e.altKey||e.metaKey||e.shiftKey||e.target.closest?.('input,select,textarea,[contenteditable]'))return;if(e.key.toLowerCase()==='p'){e.preventDefault();toggle();}else if(e.key.toLowerCase()==='r'){e.preventDefault();reset();}});
 configure();
})();
