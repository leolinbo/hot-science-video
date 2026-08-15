import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import type {TimelineSubtitle} from './types';

const HIGHLIGHT_COLOR = '#FFD84D';

/**
 * 字幕层：一屏只显示当前短句（分句规则），安全区底部。
 * 词级高亮：subtitle.words 提供 {word, from_frame, to_frame} 时，
 * 当前发音词高亮（由 transcribe.py --word-level 的词时间派生）。
 */
export const SubtitleLayer: React.FC<{subtitles: TimelineSubtitle[]}> = ({subtitles}) => {
  const frame = useCurrentFrame();
  const sub = subtitles.find((s) => frame >= s.from_frame && frame < s.to_frame);
  if (!sub) return null;

  const base: React.CSSProperties = {
    fontFamily: 'SimHei',
    fontWeight: 'bold',
    fontSize: 62,
    color: '#ffffff',
    textShadow: '0 4px 12px rgba(0,0,0,0.9), 0 0 4px rgba(0,0,0,0.9)',
    textAlign: 'center',
    lineHeight: 1.35,
    maxWidth: 1500,
  };

  if (sub.words?.length) {
    return (
      <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 80}}>
        <div style={base}>
          {sub.words.map((w, i) => {
            const active = frame >= w.from_frame && frame < w.to_frame;
            return (
              <span key={i} style={active ? {color: HIGHLIGHT_COLOR} : undefined}>
                {w.word}
              </span>
            );
          })}
        </div>
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 80}}>
      <div style={base}>{sub.text}</div>
    </AbsoluteFill>
  );
};
