import React from 'react';
import {AbsoluteFill, Sequence, continueRender, delayRender, staticFile} from 'remotion';
import {Scene} from './Scene';
import {SubtitleLayer} from './SubtitleLayer';
import {assetUrl} from './assetUrl';
import type {Timeline} from './types';

const FONT_CSS = `@font-face{font-family:'SimHei';src:url('${staticFile('simhei.ttf')}') format('truetype');font-weight:normal;}
@font-face{font-family:'SimHei';src:url('${staticFile('simhei.ttf')}') format('truetype');font-weight:bold;}`;

export interface VideoProps {
  timeline: Timeline | null;
}

// 预加载全部素材，避免渲染首帧时图片未就绪（竞态：大背景图首次请求会空白）
const usePreloadImages = (timeline: Timeline | null): void => {
  React.useEffect(() => {
    if (!timeline) return;
    const handle = delayRender('preload materials');
    const urls = new Set<string>();
    for (const scene of timeline.scenes) {
      if (scene.background?.src) urls.add(scene.background.src);
      for (const el of scene.elements) urls.add(el.src);
    }
    const resolved = [...urls]; // 原始素材 src（load 内部转 assetUrl）
    // 素材由 staticFile 清单驱动 URL 服务。重试仅作兜底（同 URL，等复制/服务器就绪；
    // staticFile URL 带 hash，不能加查询参数，否则清单匹配失败）。
    const load = (src: string, attempts = 6): Promise<void> =>
      new Promise<void>((res) => {
        const img = new Image();
        img.onload = () => res();
        img.onerror = () => {
          if (attempts > 0) setTimeout(() => load(src, attempts - 1).then(res), 1000);
          else res(); // 最终失败不阻塞渲染（画面缺图由审稿发现）
        };
        img.src = assetUrl(src);
      });
    Promise.all(resolved.map((u) => load(u))).then(() => continueRender(handle));
  }, [timeline]);
};

export const calculateMetadata = ({
  props,
}: {
  props: VideoProps;
}): {durationInFrames: number; fps: number; width: number; height: number} => {
  const tl = props.timeline;
  return {
    durationInFrames: tl?.duration_in_frames ?? 1,
    fps: tl?.fps ?? 30,
    width: tl?.width ?? 1920,
    height: tl?.height ?? 1080,
  };
};

export const Video: React.FC<VideoProps> = ({timeline}) => {
  usePreloadImages(timeline);
  if (!timeline) {
    return <AbsoluteFill style={{backgroundColor: '#000'}} />;
  }
  return (
    <AbsoluteFill style={{backgroundColor: '#0b1026'}}>
      <style>{FONT_CSS}</style>
      {timeline.scenes.map((scene) => (
        <Sequence
          key={scene.id}
          from={scene.from_frame}
          durationInFrames={Math.max(1, scene.to_frame - scene.from_frame)}
        >
          <Scene scene={scene} rootDir={timeline.root_dir} />
        </Sequence>
      ))}
      <SubtitleLayer subtitles={timeline.subtitles} />
    </AbsoluteFill>
  );
};
