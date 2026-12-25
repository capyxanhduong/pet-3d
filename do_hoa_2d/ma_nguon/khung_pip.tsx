import {Video} from '@remotion/media';
import {AbsoluteFill, staticFile} from 'remotion';
import {INK} from './phong_chu';
import {usePop} from './hieu_ung_bat';

// Outer box y = 180-760, x = 60-1020. Double border: 6 px white inside 5 px ink -> 938x558 picture.
export const PipFrame: React.FC<{src: string}> = ({src}) => {
  const {scale, opacity} = usePop();
  return (
    <AbsoluteFill>
      <div
        style={{
          position: 'absolute',
          left: 60,
          top: 180,
          width: 960,
          height: 580,
          boxSizing: 'border-box',
          borderRadius: 28,
          border: `5px solid ${INK}`,
          background: INK,
          boxShadow: '0 14px 36px rgba(24,24,27,0.38)',
          scale: String(scale),
          opacity,
        }}
      >
        <div style={{width: '100%', height: '100%', boxSizing: 'border-box', borderRadius: 23, border: '6px solid #FFFFFF', background: '#FFFFFF', overflow: 'hidden'}}>
          <Video src={staticFile(src)} muted style={{width: '100%', height: '100%', objectFit: 'cover', borderRadius: 17, display: 'block'}} />
        </div>
      </div>
    </AbsoluteFill>
  );
};
