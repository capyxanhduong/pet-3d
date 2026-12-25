import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {FONT, INK} from './phong_chu';
import {usePop} from './hieu_ung_bat';

export const RewindOverlay: React.FC = () => {
  const frame = useCurrentFrame();
  const {scale, opacity} = usePop();
  // gentle: at most 16 % white, about 3 pulses per second
  const flash = 0.08 * (1 + Math.cos((frame / 10) * Math.PI * 2));
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{background: '#FFFFFF', opacity: flash * opacity}} />
      <div
        style={{
          position: 'absolute',
          left: 60,
          top: 84,
          display: 'flex',
          alignItems: 'center',
          gap: 16,
          padding: '10px 32px 10px 26px',
          borderRadius: 999,
          background: INK,
          border: '4px solid #FFFFFF',
          color: '#FFFFFF',
          fontFamily: FONT,
          fontWeight: 800,
          fontSize: 42,
          lineHeight: 1.25,
          scale: String(scale),
          opacity,
        }}
      >
        <svg width={56} height={36} viewBox="0 0 28 18" fill="currentColor" style={{translate: `${-3 * Math.abs(Math.sin(frame / 4))}px 0`}}>
          <path d="M13 1v16L1 9zM27 1v16L15 9z" />
        </svg>
        TUA LẠI
      </div>
    </AbsoluteFill>
  );
};
