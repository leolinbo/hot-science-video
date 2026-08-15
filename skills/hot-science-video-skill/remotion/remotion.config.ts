import {Config} from '@remotion/cli/config';

// 成片规格：1920×1080 / 30fps / H.264（推文规格）
Config.setVideoImageFormat('jpeg');
Config.setOverwriteOutput(true);
Config.setPixelFormat('yuv420p');
Config.setCodec('h264');
Config.setConcurrency(4);
// 用 chrome-headless-shell 渲染（本机 ms-playwright 缓存已有，免下载；
// Remotion 自带下载在国内网络不可用；本机 Chrome 132+ 已移除旧 headless 模式）
Config.setBrowserExecutable(
  'C:\\Users\\Administrator\\AppData\\Local\\ms-playwright\\chromium_headless_shell-1234\\chrome-headless-shell-win64\\chrome-headless-shell.exe'
);
