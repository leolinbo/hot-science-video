// 素材 URL 统一解析：预加载与 Scene img 必须用完全相同的 URL（共享浏览器缓存）。
// 必须用 staticFile()（清单驱动，带 hash 的 URL）——裸路径/根相对 URL 服务器一律 404
// （Remotion 的静态服务器按 bundle 时 index.html 内嵌的 public 文件清单精确匹配）。
// ⚠️ 渲染前必须清 webpack cache（node_modules/.cache/webpack）：复用旧 bundle 时
// 清单不含后加入的素材 → staticFile URL 404。清缓存重建 bundle 后清单含全部素材。
import {staticFile} from 'remotion';

export const assetUrl = (src: string, extraQuery = ''): string => {
  if (src.startsWith('http')) return src;
  if (/^[a-zA-Z]:[\\/]/.test(src)) {
    // 绝对路径：file://（encodeURI；Chrome 无 --allow-file-access 时不可用，保留兜底）
    const norm = src.replace(/\\/g, '/').replace(/^([a-zA-Z]):/, (_m: string, d: string) => d.toLowerCase() + ':');
    return (
      'file:///' +
      norm
        .split('/')
        .map((seg) => encodeURIComponent(seg))
        .join('/')
    );
  }
  const base = src.startsWith('01_素材库/')
    ? `assets/${src.slice('01_素材库/'.length)}`
    : src.replace(/^\//, '');
  return `${staticFile(`/${base}`)}${extraQuery}`;
};
