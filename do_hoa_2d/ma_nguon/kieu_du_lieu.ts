// Mirrors tap/tapXX/tu_ngu.json and nhip_phim.json. All frames are 0-based at 30 fps; end is exclusive.
export type Word = {word: string; start_frame: number; end_frame: number};
export type Span = {start_frame: number; end_frame: number};
// Positions are the centre of the item in the 1080x1920 frame. Several items may be on screen at once.
export type KyHieu = 'cham_than' | 'dau_x' | 'trai_tim' | 'song_mui' | 'mui_ten' | 'vong_tron' | 'dau_tich' | 'vong_dut_net' | 'tia_hanh_dong';
// duong_di: one [x, y] per frame of the span, for graphics that follow something while the camera moves.
export type Callout = Span & {x?: number; y?: number; duong_di?: [number, number][]} & (
    | {type: 'thoi_gian'; text: string; huong?: 'toi' | 'lui' | 'khong'; dem?: boolean}
    | {type: 'chu_thich'; text: string; kieu?: 'the' | 'chu_noi'; dem?: boolean; mau?: string}
    | {type: 'bieu_tuong'; ky_hieu: KyHieu; x: number; y: number; co?: number; goc_do?: number; mau?: string}
  );
export type Pip = Span & {src: string};
export type EpisodeProps = {
  total_frames: number;
  main: string; // file names inside the public dir, resolved by cong_cu/xuat_2d.py
  words: Word[];
  emphasis: string[];
  callouts: Callout[];
  pips: Pip[];
  rewinds: Span[];
};
