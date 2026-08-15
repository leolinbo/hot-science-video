export interface TimelineElement {
  id: string;
  src: string;
  type: 'character' | 'prop' | 'concept';
  layer: number;
  x?: number;
  y?: number;
  width?: number;
  height?: number;
  enter: 'left' | 'right' | 'fade' | 'none';
  exit: 'fade' | 'none';
  float: boolean;
  in_frame: number;
  out_frame: number;
}

export interface TimelineBackground {
  src: string;
  fit?: 'cover' | 'contain';
}

export interface TimelineScene {
  id: string;
  from_frame: number;
  to_frame: number;
  background?: TimelineBackground;
  elements: TimelineElement[];
}

export interface SubtitleWord {
  word: string;
  from_frame: number;
  to_frame: number;
}

export interface TimelineSubtitle {
  id: string;
  scene_id: string;
  text: string;
  from_frame: number;
  to_frame: number;
  words?: SubtitleWord[];
}

export interface Timeline {
  fps: number;
  width: number;
  height: number;
  duration_in_frames: number;
  root_dir: string;
  scenes: TimelineScene[];
  subtitles: TimelineSubtitle[];
}
