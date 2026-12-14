// シナリオ（game.json・章の JSON）と、遊びの状態の型。
// エンジンの動きを変えないための型なので、書ける項目は今のシナリオに合わせて広めにしてある（細かい検証は第2段で足す）
// このファイルは型だけで、JavaScript には何も出力されない

/** 条件式（例 "flag:a && !here:deck"）。空や省略は「いつでも」 */
type Cond = string | null | undefined;
/** 効果（例 "flag:a"・"give:item"・"event:x"） */
type Effect = string;

/** 返事や調べる・着いたときの文の1つ分 */
interface Rule {
  if?: Cond;
  text?: string;
  do?: Effect[];
  card?: string | boolean;
  cardId?: string;
  note?: string;
  hints?: string[];
  optional?: boolean;
  /** 着いたときの文（arrive）で、読み終えるまでボタンを出さない */
  pause?: boolean;
  seq?: Rule[];
  [k: string]: any;
}
/** ルールは1つ、条件つきの並び、順番に出す seq、のどれか */
type RuleSet = string | Rule | Rule[];

interface PersonDef { name: string; short?: string; [k: string]: any }
interface PlaceRef { id: string; if?: Cond }
interface ObjDef { name: string; if?: Cond }

interface LocationDef {
  name: string;
  bg?: string | { if?: Cond; bg: string }[];
  unlock?: Cond;
  people?: (string | PlaceRef)[];
  objs?: Record<string, string | ObjDef>;
  arrive?: RuleSet;
  [k: string]: any;
}
interface TalkDef { topics?: Record<string, RuleSet>; [k: string]: any }
interface EventDef {
  place?: string;
  bg?: string | null;
  small?: string;
  pages: string[];
  do?: Effect[];
  bgm?: string | null;
  bgmKeep?: boolean;
  hush?: boolean | number;
  amb?: string | null;
  [k: string]: any;
}
/** ステップ制の1段。必須（need）がそろって at の場所へ移ると、do を実行して次の段へ */
interface StepDef {
  id: string;
  /** 必須：この条件がそろうと次へ進める */
  need: Cond;
  /** 準必須：進む前に、まだそろっていなければ一度だけ確かめる */
  semi?: Cond;
  /** 移行のきっかけになる場所（省略すると、必須がそろった時点で進む） */
  at?: string;
  do?: Effect[];
  /** 必須がそろったあと、助手に相談したときの台詞 */
  ready?: string;
  /** 準必須が残っているときの確かめの台詞 */
  semiAsk?: string;
}
interface ChapterDef {
  id?: string;
  label?: string;
  title?: string;
  start: { loc: string; text?: string; do?: Effect[] };
  locations: Record<string, LocationDef>;
  /** 試遊ボットで「意図どおり」とする検出（"bgm"：章を通して同じ曲）。一覧から外し、件数だけ出す */
  botOk?: "bgm"[];
  /** 電話で話せる人：{人のid: 条件}。その場にいなくても「電話」から話せる（名前の札には出さない） */
  phone?: Record<string, string>;
  look?: Record<string, any>;
  talk?: Record<string, any>;
  show?: Record<string, Record<string, RuleSet>>;
  events?: Record<string, EventDef>;
  triggers?: Rule[];
  onMove?: Rule[];
  contradictions?: any[];
  accuse?: any;
  choices?: Record<string, any>;
  think?: any;
  /** ステップ制（第3作から）。条件式では step:<id> でいまのステップを判定できる */
  steps?: StepDef[];
  [k: string]: any;
}
/** タイトル画面（はじめから／つづきから が出る画面） */
interface TitleScreenDef {
  eyebrow?: string;
  /** 題（<br> 可） */
  title: string;
  lead?: string;
  /** 敷く背景（src/bg の名前）。絵の上に暗いグラデーションを重ね、彩度を落として敷く。なければ無地 */
  bg?: string;
  /**
   * 背景の暗さ [上, 下]（0〜1。重ねる黒の濃さ）。省略時は [0.41, 0.80]
   * @minItems 2
   * @maxItems 2
   */
  bgDim?: number[];
}
interface GameData {
  id: string;
  title?: string;
  start: string;
  chapters: Record<string, ChapterDef>;
  people: Record<string, PersonDef>;
  items?: Record<string, string>;
  docs?: Record<string, { title: string; text: string }>;
  topics?: Record<string, string>;
  endings?: Record<string, any>;
  audio?: any;
  assets?: { bg?: Record<string, string>; [k: string]: any };
  fixedLayout?: boolean;
  talkPause?: boolean;
  docView?: boolean;
  lookHint?: string;
  /** 読み終えた話題・調べ物に「済」を付けて淡くする */
  doneMarks?: boolean;
  /** 色の変数の差し替え（例 {"--bg": "#f3eee3"}） */
  theme?: Record<string, string>;
  /** 見た目の型（"darkgold"：ダークのパネルに金の細罫、太字を使わない書体） */
  look?: string;
  titleScreen?: TitleScreenDef;
  needTalkHint?: string;
  needLookHint?: string;
  semiAsk?: string;
  [k: string]: any;
}

/** 遊びの状態（そのまま localStorage に保存される。形を変えるとセーブの互換が切れる） */
interface GameState {
  chapter: string;
  loc: string | null;
  f: Record<string, any>;
  v: Record<string, any>;
  items: string[];
  seq: Record<string, any>;
  done: boolean;
  log: { c?: string; l?: string | null; p?: string | null; t: string; pin?: boolean }[];
  cards: any[];
  memo: string;
  seenCards: number;
  docs?: string[];
  notes?: any[];
  [k: string]: any;
}

/** 効果を実行したあとに、まとめて進める行き先 */
interface Pending {
  goto?: string; puzzle?: string; ending?: string; chapter?: string; event?: string;
  board?: string; choice?: string; search?: string;
  [k: string]: any;
}

interface Window { webkitAudioContext?: typeof AudioContext; __mg?: any }

/** 作品選択（hub/hub.json） */
interface HubSeries { id: string; name: string; lead?: string; note?: string; [k: string]: any }
interface HubGame {
  id: string;
  series: string;
  title: string;
  path: string;
  /** play：公開 / debug：?debug のときだけ / soon：近日 */
  status: "play" | "debug" | "soon";
  tag?: string;
  era?: string;
  lead?: string;
  thumb?: string;
  trilogy?: boolean;
  /** この作品をクリアすると開く（作品の id） */
  requires?: string;
  [k: string]: any;
}
interface HubData {
  eyebrow?: string;
  lead?: string;
  order?: string;
  series: HubSeries[];
  games: HubGame[];
  /** 隠しエピローグ。シリーズごとに1つ（1つだけなら配列にしなくてよい） */
  epilogue?: HubGame | HubGame[];
  [k: string]: any;
}

/** games/<id>/src/game.json（組み立て前）。chapters は章の id の並び（中身は ch*.json）。assets は組み立てで足される */
interface GameSource extends Omit<GameData, "chapters" | "assets"> {
  /** 章の id を遊ぶ順に（games/<id>/src/<章id>.json） */
  chapters: string[];
}
