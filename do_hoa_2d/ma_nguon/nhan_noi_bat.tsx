import {AbsoluteFill} from 'remotion';
import {FONT, INK} from './phong_chu';
import {usePop} from './hieu_ung_bat';
import type {Callout} from './kieu_du_lieu';

const STYLE = {
  metric: {background: '#FFFFFF', border: 4, color: INK, icon: 'temp'},
  upgrade: {background: '#22C55E', border: 5, color: '#FFFFFF', icon: 'check'},
  alert: {background: '#EF4444', border: 5, color: '#FFFFFF', icon: 'alert'},
} as const;

const PATHS: Record<string, React.ReactNode> = {
  check: <path d="M4 13l5 5L20 6" />,
  alert: <path d="M12 4v10M12 19.5v.5" />,
  temp: <path d="M10 14V5a2 2 0 0 1 4 0v9a4.5 4.5 0 1 1-4 0zM12 9v8" />,
  sun: (
    <path d="M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.4 1.4M17.6 17.6L19 19M19 5l-1.4 1.4M6.4 17.6L5 19" />
  ),
  drop: <path d="M12 3c4 5 6 8 6 11a6 6 0 0 1-12 0c0-3 2-6 6-11z" />,
};

export const CalloutPill: React.FC<Callout & {y: number}> = ({type, text, icon, color, y}) => {
  const {scale, opacity} = usePop();
  const s = STYLE[type];
  const shape = icon ?? s.icon;
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', top: y, width: '100%', display: 'flex', justifyContent: 'center', translate: '0 -50%'}}>
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 18,
            maxWidth: 960,
            padding: '16px 40px 16px 32px',
            borderRadius: 999,
            background: color ?? s.background,
            border: `${s.border}px solid ${INK}`,
            boxShadow: '0 8px 0 rgba(24,24,27,0.25)',
            color: s.color,
            fontFamily: FONT,
            fontWeight: 800,
            fontSize: 50,
            lineHeight: 1.25,
            whiteSpace: 'nowrap',
            scale: String(scale),
            opacity,
          }}
        >
          {shape === 'none' ? null : (
            <svg width={50} height={50} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={3.2} strokeLinecap="round" strokeLinejoin="round">
              {PATHS[shape]}
            </svg>
          )}
          {text}
        </div>
      </div>
    </AbsoluteFill>
  );
};
