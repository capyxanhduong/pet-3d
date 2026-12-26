import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {FONT, INK} from './phong_chu';
import {usePop} from './hieu_ung_bat';
import type {Callout, KyHieu} from './kieu_du_lieu';

const PAPER = '#FFFDF7';
const NIGHT = 'rgba(24,24,27,0.78)';

// Everything is anchored by its centre at (x, y) in the 1080x1920 frame.
const Anchor: React.FC<{x: number; y: number; children: React.ReactNode}> = ({x, y, children}) => {
  const {scale, opacity} = usePop();
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', left: x, top: y, translate: '-50% -50%', scale: String(scale), opacity, width: 'max-content'}}>
        {children}
      </div>
    </AbsoluteFill>
  );
};

const card = (dem: boolean, border: number): React.CSSProperties => ({
  display: 'flex',
  alignItems: 'center',
  gap: 12,
  background: dem ? NIGHT : PAPER,
  color: dem ? PAPER : INK,
  border: `${border}px solid ${INK}`,
  boxShadow: '0 5px 0 rgba(24,24,27,0.22)',
  fontFamily: FONT,
  fontWeight: 800,
  lineHeight: 1.3,
  whiteSpace: 'nowrap',
});

const Arrows: React.FC<{back: boolean}> = ({back}) => (
  <svg width={40} height={26} viewBox="0 0 28 18" fill="currentColor" style={{rotate: back ? '180deg' : '0deg'}}>
    <path d="M1 1l12 8-12 8zM15 1l12 8-12 8z" />
  </svg>
);

// ---- hand-drawn symbols: viewBox 100x100, ink underneath and colour on top
const Stroke: React.FC<{d: string; color: string; width?: number; dash?: string}> = ({d, color, width = 13, dash}) => (
  <g fill="none" strokeLinecap="round" strokeLinejoin="round" strokeDasharray={dash}>
    <path d={d} stroke={INK} strokeWidth={width + 9} />
    <path d={d} stroke={color} strokeWidth={width} />
  </g>
);

const HEART = 'M50 82C22 62 12 48 12 34a19 19 0 0 1 38-4 19 19 0 0 1 38 4c0 14-10 28-38 48z';

const COLOURS: Record<KyHieu, string> = {
  cham_than: '#FFB84D',
  dau_x: '#EF4444',
  trai_tim: '#FF6B8A',
  song_mui: '#FFFDF7',
  mui_ten: '#FFB84D',
  vong_tron: '#FFFDF7',
  dau_tich: '#3FB45B',
  vong_dut_net: '#FFC531',
  tia_hanh_dong: '#FFFDF7',
};

const Symbol: React.FC<{kind: KyHieu; size: number; colour: string; angle: number}> = ({kind, size, colour, angle}) => {
  const frame = useCurrentFrame();
  const beat = 1 + 0.07 * Math.sin(frame / 4);
  const svg = (children: React.ReactNode, style?: React.CSSProperties) => (
    <svg width={size} height={size} viewBox="0 0 100 100" style={{overflow: 'visible', display: 'block', ...style}}>
      {children}
    </svg>
  );
  if (kind === 'cham_than') {
    return svg(<Stroke d="M50 14v46M50 86v.5" color={colour} width={17} />, {scale: String(beat)});
  }
  if (kind === 'dau_x') {
    return svg(<Stroke d="M20 20l60 60M80 20L20 80" color={colour} width={16} />, {scale: String(beat)});
  }
  if (kind === 'trai_tim') {
    // three small hearts that rise and fade, one after another
    return svg(
      [0, 1, 2].map((i) => {
        const t = ((frame + i * 8) % 24) / 24;
        return (
          <g key={i} opacity={Math.min(1, 2 * (1 - t))} transform={`translate(${(i - 1) * 32 + 19} ${30 - 62 * t}) scale(0.62)`}>
            <path d={HEART} fill={colour} stroke={INK} strokeWidth={11} strokeLinejoin="round" />
          </g>
        );
      }),
    );
  }
  if (kind === 'song_mui') {
    return svg(
      [20, 50, 80].map((x, i) => {
        const lift = ((frame + i * 5) % 20) / 20;
        return (
          <g key={x} transform={`translate(0 ${8 - 16 * lift})`}>
            <Stroke d={`M${x} 86c-13-12 13-22 0-36s13-22 0-36`} color={colour} width={8} />
          </g>
        );
      }),
    );
  }
  if (kind === 'mui_ten') {
    const nudge = 7 * Math.abs(Math.sin(frame / 5));
    return svg(
      <g transform={`translate(${nudge} 0)`}>
        <Stroke d="M10 50h70M56 24l28 26-28 26" color={colour} width={14} />
      </g>,
      {rotate: `${angle}deg`},
    );
  }
  if (kind === 'dau_tich') {
    // green button with a white tick: closes one loop of the story
    const bounce = 1 + 0.18 * Math.exp(-frame / 5) * Math.sin(frame / 1.7);
    return svg(
      <>
        <circle cx={50} cy={50} r={44} fill={colour} stroke={INK} strokeWidth={8} />
        <path d="M29 52l15 15 28-32" fill="none" stroke="#FFFFFF" strokeWidth={13} strokeLinecap="round" strokeLinejoin="round" />
      </>,
      {scale: String(bounce)},
    );
  }
  if (kind === 'vong_dut_net') {
    const blink = frame % 14 < 9 ? 1 : 0.25;
    return svg(<Stroke d="M50 6a44 44 0 1 1-.1 0z" color={colour} width={8} dash="24 22" />, {opacity: blink, rotate: `${frame}deg`});
  }
  if (kind === 'tia_hanh_dong') {
    // three short comic strokes, popping
    const push = frame % 8 < 4 ? 0 : 7;
    return svg(
      <g transform={`translate(${push} ${-push})`}>
        <Stroke d="M14 46l20 8M36 16l10 24M72 10l-6 26" color={colour} width={9} />
      </g>,
      {rotate: `${angle}deg`},
    );
  }
  return svg(<Stroke d="M50 6a44 44 0 1 1-.1 0z" color={colour} width={6} dash="20 17" />, {rotate: `${frame * 1.5}deg`});
};

export const CalloutPill: React.FC<Callout & {x: number; y: number}> = (props) => {
  const frame = useCurrentFrame();
  const path = props.duong_di;
  const [x, y] = path?.length ? path[Math.min(frame, path.length - 1)] : [props.x, props.y];
  const c = {...props, x, y};
  if (c.type === 'bieu_tuong') {
    const big = c.ky_hieu === 'vong_tron' || c.ky_hieu === 'vong_dut_net' || c.ky_hieu === 'trai_tim';
    const size = c.co ?? (big ? 84 : 72);
    return (
      <Anchor x={c.x} y={c.y}>
        <Symbol kind={c.ky_hieu} size={size} colour={c.mau ?? COLOURS[c.ky_hieu]} angle={c.goc_do ?? 0} />
      </Anchor>
    );
  }
  const dem = c.dem ?? false;
  if (c.type === 'thoi_gian') {
    const huong = c.huong ?? 'khong';
    return (
      <Anchor x={c.x} y={c.y}>
        <div style={{...card(dem, 3.5), borderRadius: 999, padding: '8px 28px', fontSize: 36}}>
          {huong === 'khong' ? null : <Arrows back={huong === 'lui'} />}
          {c.text}
        </div>
      </Anchor>
    );
  }
  if (c.kieu === 'chu_noi') {
    // bold text straight on the picture, outlined so it reads on any background
    return (
      <Anchor x={c.x} y={c.y}>
        <div
          style={{
            fontFamily: FONT,
            fontWeight: 800,
            fontSize: 44,
            lineHeight: 1.3,
            whiteSpace: 'nowrap',
            color: c.mau ?? (dem ? PAPER : INK),
            WebkitTextStroke: `10px ${dem ? INK : PAPER}`,
            paintOrder: 'stroke fill',
            strokeLinejoin: 'round',
          }}
        >
          {c.text}
        </div>
      </Anchor>
    );
  }
  return (
    <Anchor x={c.x} y={c.y}>
      <div style={{...card(dem, 4), borderRadius: 14, padding: '8px 22px', fontSize: 38}}>{c.text}</div>
    </Anchor>
  );
};
