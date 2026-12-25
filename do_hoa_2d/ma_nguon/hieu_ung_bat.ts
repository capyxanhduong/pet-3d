import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

// Pop in over ~10 frames, pop out over the last 6. Inside a Sequence, durationInFrames is the Sequence's.
export const usePop = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const enter = spring({frame, fps, durationInFrames: 10, config: {damping: 13, stiffness: 180}});
  const exit = interpolate(frame, [durationInFrames - 6, durationInFrames], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  return {scale: 0.6 + 0.4 * enter - 0.25 * (1 - exit), opacity: Math.min(1, enter * 2, exit)};
};
