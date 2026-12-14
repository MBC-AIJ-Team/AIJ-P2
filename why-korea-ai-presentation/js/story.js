'use strict';

const data = window.STORY_DATA;
const audience = window.AUDIENCE_DATA;
const byId = id => document.getElementById(id);
const stage = byId('stage');
const scenes = Array.from(stage.querySelectorAll('.scene'));
const clockLimit = 15 * 60;
const clip = byId('clip');
let current = 0;
let lastWheel = -Infinity;
let wheelDelta = 0;
let lastWheelEvent = -Infinity;
let elapsed = 0;
let started = null;
let wallReady = false;
const withheldThumbnails = new Set(["en/EP081","en/EP089","en/EP093","en/EP098","en/EP099","ko/EP081","ko/EP098","ko/EP099"]);
let wallLanguage = 'ko';

const subjects = [
  '100편의 제작표, 대본과 자막을 에피소드 단위로 연결하고, 관측된 영상에 시청 지표와 원본 근거를 붙였습니다.',
  '같은 에피소드의 제목판을 비교하고, 채널 지역·연령 구성과 관측값의 예외에서 새로운 질문을 찾았습니다.',
  '원문과 수치를 확인해 탐사기사 초안을 만들고, 공식 조사와 제작표를 비교해 후속 콘텐츠의 소재를 찾았습니다.',
];

const evidence = [
  [
    "기획과 제작",
    "한국문화 콘텐츠 100편을 제작했습니다. 콘텐츠 월에서 한영 제목을 확인할 수 있습니다.",
    "https://github.com/MBC-AIJ-Team/AIJ-P2/blob/7164f75083084bb67139285b66d30938e8fb4879/README.md#01-프로젝트-한눈에-보기",
    "프로젝트 소개"
  ],
  [
    "자료 구조와 분석 방법",
    "제작 콘텐츠와 시청 기록을 연결해 제목판별 시청 성과를 비교했습니다.",
    "https://github.com/MBC-AIJ-Team/AIJ-P2/blob/7164f75083084bb67139285b66d30938e8fb4879/docs/portfolio/data-and-analysis.md",
    "자료와 분석 방법"
  ],
  [
    "제목판 비교 · RQ02",
    "같은 EP의 한국어·영어 제목판 57쌍에서 유효 조회수를 비교했습니다.",
    "https://github.com/MBC-AIJ-Team/AIJ-P2/blob/7164f75083084bb67139285b66d30938e8fb4879/docs/portfolio/data-and-analysis.md",
    "제목판 비교"
  ],
  [
    "EP024 · EVD-005601",
    "발표 영상은 한국어판이며 이상값은 영어판 관측값입니다. 포함·제외 분석을 대조했습니다.",
    "https://github.com/MBC-AIJ-Team/AIJ-P2/blob/7164f75083084bb67139285b66d30938e8fb4879/docs/portfolio/data-and-analysis.md#798초-기록과-시청-구성",
    "이상값과 민감도"
  ],
  [
    "해외한류실태조사 · RQ03/RQ05",
    "문화체육관광부·한국국제문화교류진흥원의 2026 해외한류실태조사 요약편 2·34쪽을 참고했습니다.",
    "https://github.com/MBC-AIJ-Team/AIJ-P2/blob/7164f75083084bb67139285b66d30938e8fb4879/docs/portfolio/data-and-analysis.md",
    "조사와 콘텐츠 비교"
  ],
  [
    "RAG·GraphRAG와 사실 판정",
    "최초 독립평가와 이후 로컬 시험을 구분해 기록했습니다.",
    "https://github.com/MBC-AIJ-Team/AIJ-P2/blob/7164f75083084bb67139285b66d30938e8fb4879/docs/portfolio/editorial-validation.md",
    "편집 검증 기록"
  ],
  [
    "QLoRA · 학습 승인",
    "이용 조건과 실행 승인 단계에서 보류했습니다. 소규모 사전 검증을 진행했습니다.",
    "https://github.com/MBC-AIJ-Team/AIJ-P2/blob/7164f75083084bb67139285b66d30938e8fb4879/docs/portfolio/editorial-validation.md#학습과-도구-호출-경계",
    "학습 승인 검토"
  ],
  [
    "시연과 뉴스저널",
    "v2.4 저장 화면과 뉴스저널 v1.7의 공개 발췌를 제공합니다. 6쪽에서 다룬 이상값의 발생 원인은 보류 상태입니다.",
    "https://github.com/MBC-AIJ-Team/AIJ-P2/blob/7164f75083084bb67139285b66d30938e8fb4879/docs/portfolio/reproducibility.md",
    "최종 산출물 검증 기록",
    "assets/journal-v17-page-01.png",
    "뉴스저널 v1.7 1쪽 · 표지 발췌",
    "assets/journal-v17-page-02.png",
    "뉴스저널 v1.7 2쪽 · 편집자 서문 발췌",
    "assets/journal-v17-page-04.png",
    "뉴스저널 v1.7 4쪽 · 두 제목판의 성과 발췌",
    "assets/journal-v17-page-06.png",
    "뉴스저널 v1.7 6쪽 · EP024 이상값 발췌",
    "assets/journal-v17-page-08.png",
    "뉴스저널 v1.7 8쪽 · 후속 취재 후보 발췌"
  ]
];

const demos = window.DEMO_CAPTURES;
let demoIndex = 0;
let demoFrame = 0;

function node(tag, text, className) {
  const element = document.createElement(tag);
  if (text != null) element.textContent = text;
  if (className) element.className = className;
  return element;
}

const secondsLabel = seconds => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;

function go(index, updateLocation = true, focus = true) {
  if (index < 0 || index >= scenes.length) return;
  const previous = current;
  current = index;
  if (previous !== current && !clip.paused) clip.pause();
  const scene = scenes[index];
  scenes.forEach((item, position) => { item.hidden = position !== index; });
  if (updateLocation && location.hash !== `#${scene.dataset.route}`) {
    history.pushState(null, '', `#${scene.dataset.route}`);
  }
  stage.scrollTop = 0;
  if (focus) stage.focus({preventScroll: true});
  byId('scene-count').textContent = `${String(index + 1).padStart(2, '0')} / ${scenes.length}`;
  byId('dock-title').textContent = scene.dataset.title;
  const progress = byId('progress');
  progress.setAttribute('aria-valuenow', index + 1);
  progress.firstElementChild.style.width = `${100 * (index + 1) / scenes.length}%`;
  byId('previous').disabled = index === 0;
  byId('next').disabled = index === scenes.length - 1;
  for (const button of byId('chapter-links').children) {
    if (Number(button.dataset.go) === index) button.setAttribute('aria-current', 'step');
    else button.removeAttribute('aria-current');
  }
}

function syncLocation() {
  const index = scenes.findIndex(scene => `#${scene.dataset.route}` === location.hash);
  go(index === -1 ? 0 : index, false, false);
}

// PM 승인 대본 v1.4의 장면별 배정 시간(초).
function installNavigation() {
  scenes.forEach((scene, index) => {
    const button = node('button', scene.dataset.title);
    button.type = 'button';
    button.dataset.go = index;
    button.append(node('small', secondsLabel(Number(scene.dataset.seconds))));
    byId('chapter-links').append(button);
  });
  byId('previous').addEventListener('click', () => go(current - 1));
  byId('next').addEventListener('click', () => go(current + 1));
  window.addEventListener('popstate', syncLocation);
  window.addEventListener('hashchange', syncLocation);
  document.addEventListener('keydown', event => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey || event.repeat || document.querySelector('dialog[open]')) return;
    if (event.target instanceof Element && event.target.closest('input,select,textarea,[contenteditable],video')) return;
    const useSpace = event.key === ' ' && event.target instanceof Element && !event.target.closest('button,a,summary');
    const direction = ['ArrowRight', 'ArrowDown'].includes(event.key) || useSpace ? 1 : ['ArrowLeft', 'ArrowUp'].includes(event.key) ? -1 : 0;
    if (direction) {
      event.preventDefault();
      go(current + direction);
    }
  });
  stage.addEventListener('wheel', event => {
    if (document.querySelector('dialog[open]') || event.ctrlKey || Math.abs(event.deltaX) > Math.abs(event.deltaY)) return;
    const delta = event.deltaY * (event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? stage.clientHeight : 1);
    if (delta > 0 && stage.scrollTop + stage.clientHeight < stage.scrollHeight - 2 || delta < 0 && stage.scrollTop > 2) return;
    const now = performance.now();
    if (now - lastWheelEvent > 200 || Math.sign(wheelDelta) !== Math.sign(delta)) wheelDelta = 0;
    lastWheelEvent = now;
    if (now - lastWheel < 640) return;
    wheelDelta += delta;
    if (Math.abs(wheelDelta) < 36) return;
    event.preventDefault();
    go(current + Math.sign(wheelDelta));
    lastWheel = now;
    wheelDelta = 0;
  }, {passive: false});
  byId('menu').addEventListener('click', () => byId('chapter-menu').showModal());
  const fullscreen = byId('fullscreen');
  if (!document.fullscreenEnabled) fullscreen.disabled = true;
  fullscreen.addEventListener('click', async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
    } catch {
      fullscreen.title = '전체화면을 사용할 수 없습니다. 브라우저의 전체화면 메뉴를 사용하세요.';
    }
  });
  document.addEventListener('fullscreenchange', () => {
    fullscreen.setAttribute('aria-label', document.fullscreenElement ? '전체화면 해제' : '전체화면');
  });
  syncLocation();
}

function updateClock() {
  const time = Math.floor((elapsed + (started == null ? 0 : performance.now() - started)) / 1000);
  byId('time').textContent = secondsLabel(time).padStart(5, '0');
  byId('clock').setAttribute('aria-pressed', started != null);
  byId('clock').classList.toggle('over', time > clockLimit);
  byId('clock-icon').textContent = started == null ? '▷' : 'Ⅱ';
}

function installClock() {
  byId('clock').addEventListener('click', () => {
    const now = performance.now();
    if (started == null) started = now;
    else {
      elapsed += now - started;
      started = null;
    }
    updateClock();
  });
  byId('reset-clock').addEventListener('click', () => {
    started = null;
    elapsed = 0;
    updateClock();
  });
  setInterval(() => { if (started != null) updateClock(); }, 200);
}

function loadWall() {
  if (wallReady) return;
  wallReady = true;
  const grid = byId('wall-items');
  data.episodes.forEach(episode => {
    const tile = node('button', null, 'wall-tile');
    tile.type = 'button';
    tile.dataset.episode = episode.id;
    tile.setAttribute('aria-pressed', 'false');
    tile.append(node('span', episode.id));
    grid.append(tile);
  });
  showWallLanguage(wallLanguage);
}

function showWallLanguage(language) {
  wallLanguage = language;
  const grid = byId('wall-items');
  document.querySelectorAll('[data-wall-language]').forEach(button =>
    button.setAttribute('aria-pressed', button.dataset.wallLanguage === wallLanguage));
  byId('wall-caption').textContent = `콘텐츠 100편 · ${language === 'ko' ? '한글' : 'English'}`;
  for (const [index, episode] of data.episodes.entries()) {
    const tile = grid.children[index];
    const title = language === 'ko' ? episode.title : episode.titleEn;
    tile.title = title;
    tile.setAttribute('aria-label', `${episode.id} ${title}`);
    const key = `${language}/${episode.id}`;
    const existing = tile.querySelector('img');
    if (withheldThumbnails.has(key)) {
      existing?.remove();
      tile.classList.add('title-only');
      tile.firstElementChild.textContent = `${episode.id} · ${title}`;
    } else {
      tile.classList.remove('title-only');
      tile.lastElementChild.textContent = episode.id;
      const image = existing || node('img');
      image.alt = '';
      image.loading = 'lazy';
      image.src = `assets/thumbnails/${key}.webp`;
      if (!existing) tile.prepend(image);
    }
  }
  const selected = grid.querySelector('[aria-pressed="true"]');
  if (selected) byId('wall-selection').textContent = selected.getAttribute('aria-label');
}

function selectTopic(index) {
  document.querySelectorAll('[data-topic]').forEach(button => button.setAttribute('aria-pressed', Number(button.dataset.topic) === index));
  byId('topic-note').textContent = subjects[index];
}

function installMedia() {
  for (const image of document.querySelectorAll('.hero-photos img,.sample img,.end-image img')) {
    const fallback = () => image.replaceWith(node('div', image.alt, 'broken-media'));
    if (image.complete && !image.naturalWidth) fallback();
    else image.addEventListener('error', fallback, {once: true});
  }
  const play = byId('play');
  const fallback = () => {
    byId('clip-fallback').hidden = false;
    play.disabled = true;
    play.textContent = '재생 불가';
  };
  clip.addEventListener('error', fallback);
  if (clip.error) fallback();
  for (const event of ['play', 'pause', 'ended']) clip.addEventListener(event, () => {
    play.textContent = clip.paused ? '▶ 재생' : '■ 정지';
    play.setAttribute('aria-pressed', !clip.paused);
  });
  play.addEventListener('click', async () => {
    if (!clip.paused) {
      clip.pause();
      clip.currentTime = 0;
      return;
    }
    try { await clip.play(); } catch { fallback(); }
  });
}

function setSensitivity(index) {
  const row = data.sensitivity[index];
  document.querySelectorAll('[data-sensitivity]').forEach(button => button.setAttribute('aria-pressed', Number(button.dataset.sensitivity) === index));
  byId('duration-mean').textContent = `${row.mean.toFixed(3)}초`;
  byId('duration-median').textContent = `${row.median}초`;
  byId('mean-bar').style.width = `${row.mean * 2}%`;
  byId('median-bar').style.width = `${row.median * 2}%`;
  byId('sensitivity-note').textContent = `영상 ${row.n}개 · 두 조건 모두 중앙값 34초. 막대 기준 0~50초.`;
}

function setPairResult(show) {
  byId('pair-result').hidden = !show;
  byId('pair-prompt').hidden = show;
  byId('pair-actions').hidden = !show;
  const reveal = byId('reveal');
  reveal.setAttribute('aria-expanded', show);
  reveal.textContent = show ? '결과 가리기 ↑' : '실제 결과 공개 ↓';
}

function installData() {
  const values = {...data, ...data.outlier, episodes: data.episodes.length};
  document.querySelectorAll('[data-value]').forEach(item => { item.textContent = values[item.dataset.value]; });
  const strip = byId('pair-strip');
  for (let index = 0; index < data.observedEpisodes; index++) {
    const style = index < data.ko ? '' : index < data.ko + data.en ? 'alt' : 'tie';
    strip.append(node('i', null, style));
  }
  byId('reveal').addEventListener('click', () => setPairResult(byId('pair-result').hidden));
  const candidates = byId('candidates');
  data.candidates.forEach(candidate => {
    const row = node('article');
    const track = node('div', null, 'track');
    const bar = node('i');
    bar.style.width = `${candidate.rate}%`;
    track.append(bar);
    const rate = node('small');
    rate.append(node('b', `${candidate.rate.toFixed(1)}%`), ` · 직접 매칭 ${candidate.matches}편`);
    row.append(node('strong', candidate.name), rate, track);
    candidates.append(row);
  });
  setSensitivity(0);
}

const number = new Intl.NumberFormat('ko-KR');
const percent = value => `${value.toFixed(2)}%`;
const periodLabels = {full: '전체 기간', recent: '최근 28일'};
const periodMetrics = [['koreaShare', '대한민국'], ['targetShare', '핵심 타깃 13~34세'], ['olderShare', '45세 이상']];

function audienceBar(value, max = 100) {
  const track = node('span', null, 'audience-track');
  const bar = node('i');
  bar.style.width = `${value / max * 100}%`;
  track.setAttribute('aria-hidden', 'true');
  track.append(bar);
  return track;
}

function setAudiencePeriod(key) {
  const selected = audience.periods[key];
  const other = key === 'full' ? 'recent' : 'full';
  document.querySelectorAll('[data-period]').forEach(button => button.setAttribute('aria-pressed', button.dataset.period === key));
  byId('audience-period-label').textContent = `${periodLabels[key]} · 지역 일별 기록 ${selected.start}~${selected.end}`;
  byId('audience-period-metrics').replaceChildren(...periodMetrics.map(([metric, label]) => {
    const row = node('div');
    row.append(node('b', label), node('strong', percent(selected[metric]), 'audience-value'),
      audienceBar(selected[metric]), node('small', `${periodLabels[other]} ${percent(audience.periods[other][metric])}`));
    return row;
  }));
}

function showAudience(part) {
  const reset = part === 'reset';
  if (reset) {
    part = 'a';
    setPairResult(false);
    setAudiencePeriod('full');
    setAudienceDetail('age');
    document.querySelectorAll('[data-guess]').forEach(button => button.setAttribute('aria-pressed', 'false'));
  }
  for (const key of ['a', 'b', 'c']) byId(`audience-${key}`).hidden = key !== part;
  const id = {a: 'title-05a', b: 'title-05-audience', c: 'title-05-recent'}[part];
  byId('audience-a').closest('.scene').setAttribute('aria-labelledby', id);
  stage.scrollTop = 0;
  (part === 'a' ? byId('reveal') : byId(id)).focus({preventScroll: true});
}

function setAudienceDetail(dimension) {
  const age = dimension === 'age';
  const {full, recent} = audience.periods;
  const keys = age ? ['targetShare', 'olderShare'] : ['koreaShare'];
  const rows = keys.map(key => ({
    label: periodMetrics.find(([metric]) => metric === key)[1],
    full: full[key],
    recent: recent[key],
  }));
  const scale = 100;
  document.querySelectorAll('[data-dimension]').forEach(button => button.setAttribute('aria-pressed', button.dataset.dimension === dimension));
  const chart = byId('audience-detail-chart');
  const axis = node('p', `막대 기준 0~${scale}%`, 'note audience-axis');
  chart.replaceChildren(axis, ...rows.map(row => {
    const group = node('div', null, 'audience-detail-row');
    group.append(node('b', row.label));
    for (const key of ['full', 'recent']) {
      const value = row[key];
      const barRow = node('div', null, `audience-detail-${key}`);
      barRow.append(audienceBar(value ?? 0, scale), node('span', value == null ? '미표시' : percent(value)));
      group.append(barRow);
    }
    return group;
  }));
  byId('audience-detail-source').textContent = '출처 · YouTube Studio 공개 요약 지표';
}

function installAudience() {
  const {full, recent} = audience.periods;
  const {early, comparison, pairedEngagedViews} = audience;
  const metrics = {
    'paired-ko': number.format(pairedEngagedViews.ko), 'paired-en': number.format(pairedEngagedViews.en),
    'audience-korea': percent(full.koreaShare), 'audience-total': number.format(full.views),
    'audience-korea-count': number.format(full.koreaViews), 'audience-foreign': percent(full.foreignShare),
    'audience-unreported': percent(full.unreportedShare), 'audience-target': percent(full.targetShare),
    'audience-older': percent(full.olderShare),
  };
  for (const [id, value] of Object.entries(metrics)) byId(id).textContent = value;
  byId('audience-delta').textContent = `13~34세 +${comparison.targetDeltaPp.toFixed(2)}%p · 비중 약 ${comparison.targetRatio.toFixed(2)}배`;
  byId('audience-region-delta').textContent = `초기 56일 대비 ${comparison.koreaEarlyToRecentPp.toFixed(2)}%p`;
  for (const [label, period] of [['초기 56일', early], ['최근 28일', recent]]) {
    const cell = node('div');
    cell.append(node('b', label), node('strong', percent(period.koreaShare)),
      node('small', `일평균 ${period.dailyAverage.toFixed(2)}회`));
    byId('audience-early-grid').append(cell);
  }
  byId('audience-detail-periods').textContent = `파일 표기 · 전체 ${full.exportLabel.replace('_', '~')} / 최근 ${recent.exportLabel.replace('_', '~')}. 지역 일별 마지막 기록은 ${recent.end}이며 연령 표에는 일별 날짜가 없습니다.`;
  setAudiencePeriod('full');
  setAudienceDetail('age');
}

function installDemos() {
  const summaries = ["Studio 지역·연령 구성","온돌 검색 결과","제목판 성과와 EP024 이상값","후속 주제·숏츠 대본·탐사기사 선택","REPLAY 및 사람 검토 대기"];
  demos.forEach(({title, pdf}, index) => {
    const button = node('button');
    button.type = 'button';
    button.dataset.demo = index;
    button.append(node('span', String(index + 1).padStart(2, '0'), 'route-n'), node('strong', title), node('small', summaries[index]));
    if (!pdf) button.setAttribute('aria-haspopup', 'dialog');
    byId('demo-list').append(button);
  });
  byId('demo-previous').addEventListener('click', () => moveDemoFrame(-1));
  byId('demo-next').addEventListener('click', () => moveDemoFrame(1));
  document.addEventListener('keydown', event => {
    if (!byId('replay').open) return;
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
    event.preventDefault();
    moveDemoFrame(event.key === 'ArrowLeft' ? -1 : 1);
  });
}

function openDemo(index) {
  demoIndex = index;
  demoFrame = 0;
  renderDemoFrame();
  byId('replay').showModal();
}

function moveDemoFrame(change) {
  const index = demoFrame + change;
  if (index < 0 || index >= demos[demoIndex].frames.length) return;
  demoFrame = index;
  renderDemoFrame();
}

function renderDemoFrame() {
  const {title, frames} = demos[demoIndex];
  const {file, caption, mode, source, status, date} = frames[demoFrame];
  byId('demo-title').textContent = title;
  byId('demo-mode').textContent = `${mode} · 캡처일 ${date}`;
  byId('demo-caption').textContent = caption;
  byId('demo-description').textContent = `출처 · ${source} / 검증 상태 · ${status}`;
  const visual = byId('demo-visual');
  const image = node('img');
  image.src = `assets/${file}`;
  image.alt = `${title} · ${caption}`;
  image.addEventListener('error', () => image.replaceWith(node('p', '화면 발췌를 불러올 수 없습니다.', 'broken-media')), {once: true});
  visual.replaceChildren(image);
  const open = byId('demo-open');
  open.href = image.getAttribute('src');
  open.textContent = '공개 발췌 크게 보기 ↗';
  byId('demo-pager').hidden = frames.length === 1;
  byId('demo-position').textContent = `${demoFrame + 1} / ${frames.length}`;
  byId('demo-previous').disabled = demoFrame === 0;
  byId('demo-next').disabled = demoFrame === frames.length - 1;
}

function installDialogs() {
  const sourceList = byId('source-list');
  for (const [title, description, ...links] of evidence) {
    const details = node('details');
    details.append(node('summary', title), node('p', description));
    for (let i = 0; i < links.length; i += 2) {
      const [href, text] = links.slice(i, i + 2);
      if (!href) continue;
      const anchor = node('a', text);
      anchor.href = href;
      anchor.target = '_blank';
      anchor.rel = 'noopener';
      const paragraph = node('p');
      paragraph.append(anchor);
      details.append(paragraph);
    }
    sourceList.append(details);
  }
  document.addEventListener('click', event => {
    const button = event.target.closest('button');
    if (!button) return;
    const keys = button.dataset;
    if (keys.go !== undefined) {
      button.closest('dialog')?.close();
      go(Number(keys.go));
    } else if (keys.close !== undefined) button.closest('dialog').close();
    else if (keys.dialog) {
      if (keys.dialog === 'wall') loadWall();
      byId(keys.dialog).showModal();
    } else if (keys.wallLanguage) showWallLanguage(keys.wallLanguage);
    else if (keys.topic !== undefined) selectTopic(Number(keys.topic));
    else if (keys.sensitivity !== undefined) setSensitivity(Number(keys.sensitivity));
    else if (keys.audience) showAudience(keys.audience);
    else if (keys.period) setAudiencePeriod(keys.period);
    else if (keys.dimension) setAudienceDetail(keys.dimension);
    else if (keys.demo !== undefined) openDemo(Number(keys.demo));
    else if (keys.guess) {
      document.querySelectorAll('[data-guess]').forEach(guess => guess.setAttribute('aria-pressed', guess === button));
    } else if (keys.episode) {
      byId('wall-items').querySelector('[aria-pressed="true"]')?.setAttribute('aria-pressed', false);
      button.setAttribute('aria-pressed', true);
      byId('wall-selection').textContent = button.getAttribute('aria-label');
    }
  });
}

installNavigation();
installClock();
installMedia();
installData();
installAudience();
installDemos();
installDialogs();
byId('new-topic-title').textContent = window.DEMO_CAPTURES[3].liveTopic;
selectTopic(0);
