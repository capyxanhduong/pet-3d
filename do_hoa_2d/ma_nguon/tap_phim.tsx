import {AbsoluteFill, OffthreadVideo, Sequence, staticFile} from 'remotion';
import {CalloutPill} from './nhan_noi_bat';
import {PipFrame} from './khung_pip';
import {RewindOverlay} from './tua_lai';
import {SubOverlay} from './phu_de';
import type {Callout, EpisodeProps, Span} from './kieu_du_lieu';

const at = (s: Span) => ({from: s.start_frame, durationInFrames: s.end_frame - s.start_frame});

// Defaults: time pills near the top; notes on the wall, or under the PiP window while one is showing.
const place = (c: Callout, pips: Span[]) => {
  const underPip = pips.some((p) => p.start_frame < c.end_frame && c.start_frame < p.end_frame);
  const y = c.type === 'thoi_gian' ? 260 : underPip ? 830 : 340;
  return {x: c.x ?? 540, y: c.y ?? y};
};

export const Episode: React.FC<EpisodeProps> = (p) => (
  <AbsoluteFill style={{backgroundColor: 'black'}}>
    {p.main ? (
      <OffthreadVideo src={staticFile(p.main)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
    ) : null}
    {p.rewinds.map((r, i) => (
      <Sequence key={`rewind-${i}`} name="Rewind" {...at(r)}>
        <RewindOverlay />
      </Sequence>
    ))}
    {p.pips.map((pip, i) => (
      <Sequence key={`pip-${i}`} name={`PiP ${pip.src}`} {...at(pip)}>
        <PipFrame src={pip.src} />
      </Sequence>
    ))}
    {p.callouts.map((c, i) => (
      <Sequence key={`callout-${i}`} name={`Callout ${c.type}`} {...at(c)}>
        <CalloutPill {...c} {...place(c, p.pips)} />
      </Sequence>
    ))}
    <SubOverlay words={p.words} emphasis={p.emphasis} />
  </AbsoluteFill>
);
