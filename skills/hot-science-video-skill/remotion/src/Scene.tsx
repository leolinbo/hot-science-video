import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import type {TimelineElement, TimelineScene} from './types';
import {assetUrl} from './assetUrl';

const AnimatedElement: React.FC<{el: TimelineElement; sceneFrom: number; rootDir: string}> = ({
  el,
  sceneFrom,
  rootDir,
}) => {
  const frame = useCurrentFrame();
  const elIn = el.in_frame - sceneFrom;
  const elOut = el.out_frame - sceneFrom;
  if (frame < elIn || frame >= elOut) return null;

  const enterDur = 12; // 12 帧 ≈ 0.4s 进入动画
  const exitDur = 8;
  const t = Math.min(1, Math.max(0, (frame - elIn) / enterDur));
  const exitT = Math.min(1, Math.max(0, (frame - (elOut - exitDur)) / exitDur));

  let left = el.x ?? 0;
  let top = el.y ?? 0;
  let opacity = 1;

  if (el.enter === 'left') left = interpolate(t, [0, 1], [-90, el.x ?? 0]);
  else if (el.enter === 'right') left = interpolate(t, [0, 1], [90, el.x ?? 0]);
  else if (el.enter === 'fade') opacity = interpolate(t, [0, 1], [0, 1]);
  if (el.exit === 'fade' || el.enter === 'fade') opacity *= interpolate(exitT, [0, 1], [1, 0]);
  if (el.float) top = (el.y ?? 0) + Math.sin(frame / 26) * 9;

  return (
    <img
      src={assetUrl(el.src)}
      style={{
        position: 'absolute',
        left,
        top,
        width: el.width,
        height: el.height,
        opacity,
        objectFit: 'contain',
      }}
    />
  );
};

export const Scene: React.FC<{scene: TimelineScene; rootDir: string}> = ({scene, rootDir}) => {
  return (
    <AbsoluteFill>
      {/* 背景层：交代地点与气氛 */}
      {scene.background?.src ? (
        <img
          src={assetUrl(scene.background.src)}
          style={{
            position: 'absolute',
            inset: 0,
            width: '100%',
            height: '100%',
            objectFit: scene.background.fit ?? 'cover',
          }}
        />
      ) : (
        <AbsoluteFill style={{backgroundColor: '#0b1026'}} />
      )}
      {/* 角色层 / 概念层：按 layer 排序，动画由声音时间派生 */}
      {[...scene.elements]
        .sort((a, b) => (a.layer ?? 2) - (b.layer ?? 2))
        .map((el) => (
          <AnimatedElement key={el.id} el={el} sceneFrom={scene.from_frame} rootDir={rootDir} />
        ))}
    </AbsoluteFill>
  );
};
