import {Video} from '@remotion/media';
import {AbsoluteFill, Sequence, staticFile} from 'remotion';
import {CalloutPill} from './CalloutPill';
import {PipFrame} from './PipFrame';
import {RewindOverlay} from './RewindOverlay';
import {SubOverlay} from './SubOverlay';
import type {EpisodeProps, Span} from './types';

const at = (s: Span) => ({from: s.start_frame, durationInFrames: s.end_frame - s.start_frame});

// Default pill height keeps clear of the tank floor, where the animal and the props are:
// above the tank, or over the empty glass right under the PiP window.
const calloutY = (c: Span & {y?: number}, pips: Span[]) =>
  c.y ?? (pips.some((p) => p.start_frame < c.end_frame && c.start_frame < p.end_frame) ? 850 : 600);

export const Episode: React.FC<EpisodeProps> = (p) => (
  <AbsoluteFill style={{backgroundColor: 'black'}}>
    {p.main ? (
      <Video src={staticFile(p.main)} muted style={{width: '100%', height: '100%', objectFit: 'cover'}} />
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
        <CalloutPill {...c} y={calloutY(c, p.pips)} />
      </Sequence>
    ))}
    <SubOverlay words={p.words} emphasis={p.emphasis} />
  </AbsoluteFill>
);
