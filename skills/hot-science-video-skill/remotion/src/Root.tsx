import {Composition} from 'remotion';
import {Video, calculateMetadata} from './Video';

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="Video"
      component={Video}
      calculateMetadata={calculateMetadata}
      durationInFrames={1}
      fps={30}
      width={1920}
      height={1080}
      defaultProps={{timeline: null}}
    />
  );
};
