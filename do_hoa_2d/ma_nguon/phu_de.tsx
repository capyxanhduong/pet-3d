import {AbsoluteFill, interpolate, Sequence, useCurrentFrame} from 'remotion';
import {FONT, INK} from './phong_chu';
import type {Word} from './kieu_du_lieu';

// Band y = 1230-1415, centre 1320 (the band is not symmetric around the centre line).
const CENTER_Y = 1320;
const SIZE = 66;
const STROKE = 6.5;
const MAX_CHARS = 13; // two words longer than this together are shown one at a time
const HOLD = 9; // keep a group on screen through pauses up to this many frames

type Group = {words: Word[]; from: number; to: number};

const clean = (w: string) => w.toLowerCase().replace(/[.,!?…:;"“”]/g, '');
const endsPhrase = (w: string) => /[.,!?…:;]$/.test(w);

export const groupWords = (words: Word[]): Group[] => {
  const groups: Word[][] = [];
  for (const w of words) {
    const last = groups[groups.length - 1];
    const prev = last?.[last.length - 1];
    const joins =
      last?.length === 1 &&
      !endsPhrase(prev.word) &&
      w.start_frame - prev.end_frame <= 6 &&
      prev.word.length + w.word.length < MAX_CHARS;
    if (joins) {
      last.push(w);
    } else {
      groups.push([w]);
    }
  }
  return groups.map((g, i) => {
    const end = g[g.length - 1].end_frame;
    const next = groups[i + 1]?.[0].start_frame ?? end + HOLD;
    return {words: g, from: g[0].start_frame, to: Math.max(g[0].start_frame + 1, Math.min(next, end + HOLD))};
  });
};

const Line: React.FC<{words: Word[]; emphasis: Set<string>}> = ({words, emphasis}) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill>
      <div
        style={{
          position: 'absolute',
          top: CENTER_Y,
          width: '100%',
          textAlign: 'center',
          translate: '0 -50%',
          scale: interpolate(frame, [0, 2, 3], [0.8, 1.06, 1], {extrapolateRight: 'clamp'}),
          fontFamily: FONT,
          fontWeight: 800,
          fontSize: SIZE,
          lineHeight: 1.3,
          whiteSpace: 'nowrap',
          // The stroke is centred on the outline and painted under the fill: 2x width = STROKE px outside.
          WebkitTextStroke: `${STROKE * 2}px ${INK}`,
          paintOrder: 'stroke fill',
          strokeLinejoin: 'round',
          textShadow: '0 4px 0 rgba(24,24,27,0.35)',
        }}
      >
        {words.map((w, i) => (
          <span key={i} style={{color: emphasis.has(clean(w.word)) ? '#FFB84D' : '#FFFFFF'}}>
            {i ? ' ' : ''}
            {w.word.replace(/[.,;:]$/, '')}
          </span>
        ))}
      </div>
    </AbsoluteFill>
  );
};

export const SubOverlay: React.FC<{words: Word[]; emphasis: string[]}> = ({words, emphasis}) => {
  const marked = new Set(emphasis.map(clean));
  return (
    <>
      {groupWords(words).map((g) => (
        <Sequence key={g.from} name={g.words.map((w) => w.word).join(' ')} from={g.from} durationInFrames={g.to - g.from}>
          <Line words={g.words} emphasis={marked} />
        </Sequence>
      ))}
    </>
  );
};
