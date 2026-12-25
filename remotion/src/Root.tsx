import {Composition} from 'remotion';
import {Episode} from './Episode';
import type {EpisodeProps} from './types';

const defaults: EpisodeProps = {
  total_frames: 240,
  main: '',
  words: [],
  emphasis: [],
  callouts: [],
  pips: [],
  rewinds: [],
};

export const Root: React.FC = () => (
  <Composition
    id="Episode"
    component={Episode}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={240}
    defaultProps={defaults}
    calculateMetadata={({props}) => ({durationInFrames: props.total_frames})}
  />
);
