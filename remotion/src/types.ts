// Mirrors episodes/epXX/words.json and beats.json. All frames are 0-based at 30 fps; end is exclusive.
export type Word = {word: string; start_frame: number; end_frame: number};
export type Span = {start_frame: number; end_frame: number};
export type Callout = Span & {
  type: 'metric' | 'upgrade' | 'alert';
  text: string;
  icon?: 'check' | 'alert' | 'temp' | 'sun' | 'drop' | 'none';
  color?: string; // upgrade: #22C55E | #FFB84D, alert: #EF4444 | #F97316
  y?: number; // centre, px in the 1080x1920 frame
};
export type Pip = Span & {src: string};
export type EpisodeProps = {
  total_frames: number;
  main: string; // file names inside the public dir, resolved by tools/render_remotion.py
  words: Word[];
  emphasis: string[];
  callouts: Callout[];
  pips: Pip[];
  rewinds: Span[];
};
