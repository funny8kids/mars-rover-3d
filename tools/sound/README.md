# 余晖行动配乐

`sol.py` 通过振荡器、加法合成、调频、滤波噪声和卷积生成三首原创曲目。合成不读取外部采样，随机声部指定种子。探索与竞速版回卷混响尾音。宣传片版包含车辆掠过、风暴、倒计时和发射音效。

| 文件 | 时长 | 速度 | 实测响度 | 真峰值 |
|---|---:|---:|---:|---:|
| `public/assets/audio/sol-explore.ogg` | 100 秒 | 96 BPM | −19.0 LUFS | −6.3 dBTP |
| `public/assets/audio/sol-race.ogg` | 48 秒 | 120 BPM | −19.0 LUFS | −5.9 dBTP |
| `shots/score.wav` | 36 秒 | 120 BPM | −14.0 LUFS | −2.5 dBTP |

宣传片保留 48 kHz 双声道 16 位母带，视频输出时使用整条音轨，避免重复响度归一化。24.5、25、25.5 秒为倒计时，26 秒点火，32 秒进入标题尾音。单独试编码 AAC 192/320 kbps 后均测得 −14.0 LUFS 和 −2.4 dBTP。以上为 FFmpeg EBU R128 测量，尚未人工试听。

## 复现

在项目根目录运行以下命令。需要 Python 3、NumPy、SciPy 和 imageio-ffmpeg。单独生成可将 `all` 改为 `trailer`、`explore` 或 `race`。中间文件保存在 `shots`，探索与挑战分别使用一首 Ogg。

```sh
python tools/sound/sol.py all
```

## 运行时与验证

`src/audio/audio.js` 将两条流媒体配乐、实时合成的电机、轮胎、气流、碰撞、任务操作和发射音效接入同一总线。任务广播与跃迁还使用项目原有 Kenney CC0 音效，见 `public/assets/audio/LICENSE.txt`。从素材解码时保留约 2 毫秒起音，裁去文件前端长静音。用户音量与动态衰减分开。暂停时淡出车声并降低配乐，界面仍有反馈。

启动 Vite，将下方地址换成正在运行的地址。设置环境变量 `CHROME_PATH` 可指定本机 Chromium。第一条测试从空白页用一次真实点击激活项目的 GameAudio，逐项检查流媒体、音效、暂停、静音和峰值。第二条测试从标题界面进入游戏并模拟键盘驾驶。两项均通过 AudioWorklet 记录总线输出至 `shots/sound-engine.wav` 或 `shots/sound-player.wav`，不使用麦克风。

```sh
node tools/sound/check.mjs http://127.0.0.1:5178/
node tools/sound/check.mjs http://127.0.0.1:5178/ game
```


## 本轮实测

Windows 本地 Chromium 使用严格自动播放策略，经标题页点击进入，依次按 W、Shift、Esc。总线记录为 −19.3 LUFS、−6.3 dBTP。各片段 RMS 为怠速 −22.09、驾驶 −20.64、冲刺 −17.01、暂停 −28.51 dBFS。独立音效测试覆盖按键、任务提示、计时门、成功与失误、加速、接触、沙暴、升空和暂停，录音为 −17.4 LUFS、−2.4 dBTP。音乐和效果推子同时归零、总静音分别测得稳定段零输出。程序会随机化气流与接触音，复测数值有小幅变化。



## 1.2 飞行声轨

运行 `python tools/sound/flight.py`，以 48 kHz 立体声重建 176 秒的飞行混音和两条游戏分轨。游戏精剪同播 public/audio/flight-music.ogg 和 flight-effects.ogg，各自跟随音乐与音效选项。原速和按住快进时切回事件驱动的合成音。影片使用 shots/flight.wav。
