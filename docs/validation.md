# v1.0.0 验收记录

2026-12-16，在 Steam Windows Build 8834157 进行。全部运行时测试使用独立目录、复制存档、后台离屏渲染及关闭声音的游戏进程。实测只覆盖 EL 源端，没有逐一验证 SS、EM 或 Ori2 宿主的最终屏幕。

## 从原版开始的两次构建

从顶层原版包提取 33 个 atlas、34 页 Texture2D。逐页复核图集导入索引、页序号和尺寸。每次都重新对 28 页执行 waifu2x，再打包。两次得到的 ZIP 和质量报告逐字节一致。两次的 ZIP 大小均为 15,932,076 字节。

```text
af452387368c0f36f5238f5f51dccd2753c3fe067e09b7a309f927f675bae921  LilyRuntime-SpineHD-2x.zip
```

[每个成员的 SHA-256 和逐页统计](../data/verification.json)。从 ZIP 取回的 28 个包仅含目标 Texture2D，均为单层 PF_DXT5。retoc 回读的 28 份 BC3 数据与编码结果一致。独立使用 CUE4Parse 和 CUE4Parse-Conversion 1.2.2（67d8a8e）复核了对象路径、导出数、格式、尺寸和解码。该独立探针未随仓库发布。

| 测量项目 | 判据 | 28 页最差结果 |
|---|---:|---:|
| BC3 回读与放大图的 Alpha 平均绝对误差 | 小于 3 | 0.74779 |
| 放大图 Alpha 大于 200 的区域，RGB 平均绝对误差 | 小于 10 | 2.24846 |
| 缩回原图尺寸后原不透明像素的覆盖率 | 大于 99% | 100% |
| 缩回原图尺寸后原不透明区域的 RGB 平均绝对误差 | 小于 26 | 1.49047 |

误差单位为 8 位通道数值。缩回原尺寸的统计按 2×2 像素均值计算。原 Alpha 大于 200 的像素在缩回后 Alpha 至少 128 即计为保留。这些测量检查编码、透明边缘和颜色变化，不代表主观清晰度评分。

## 实际材质对照

同一组存档分别用于原版和解压后的发行 ZIP。两组都从角色网格的材质槽读取 SpriteTexture，逐一比对对象路径及实际宽高。以下场景全部通过，详见 [bindings.json](../data/bindings.json)。

| 场景 | 检查结果 |
|---|---|
| map_church_12 的六套玩家外观 | 表行 1、2、5、7、9、11。第六套额外用原生 ReplaceSpineData 切换。六页均从 1024×256 到 2048×512 |
| 26 个可装备英灵逐个出招 | 27 页全部匹配。s2112 的槽 0 和槽 1 分别绑定主图和第二页，第二页从 128×1024 到 256×2048 |
| 逐个显示随从 rest 动作 | 26 个随从的 27 页全部匹配，与主动技能共用贴图 |
| map_church_08 的姐姐奥义 | 两组均从 100 MP 降到 0。s5020 放大，衍生技能的 s5021 维持 2048×2048 |

首次仅写入下一帧按键时触发了普通召唤，未计入奥义验收。用 LilyBridge 的玩家输入接口补上方向输入后，两组都实际触发了 s5021。另做了[标题地图往返测试](../data/reload.json)，同一进程读档两次，每轮显式加载 34 个对象，并采样四帧莉莉与黑骑士的材质。该进程正常退出。标题地图往返是额外测试，下面的脚本覆盖三组角色场景。

## 复跑角色验收

需要 PowerShell 7、EL 游戏目录、测试用 UE4SS v4.0.0（30afe5ff）、两个复制存档目录，以及用于奥义场景的 LilyBridge.dll。以上测试依赖不进入 Mod。UE4SS 的 Win64 目录需含 dwmapi.dll、ue4ss/UE4SS.dll 和 ue4ss/UE4SS-settings.ini。测试前关闭 UE4SS 控制台和 GUI。测试工具摘要见 [tools.json](../data/tools.json)。

每个存档目录提供 GameSlot_0.sav 和 SettingsSlot.sav。早期档位于初始教堂，后期档已解锁姐姐三级技能且有 100 MP。脚本将存档再次复制到各测试目录，独立加载测试脚本。运行过程中不向桌面发送键盘输入。每次使用新的输出目录。

```powershell
$test = @{
    Game = 'C:\Game\Steam\steamapps\common\ENDER LILIES'
    LoaderBin = 'C:\EL-Test\Win64'
    EarlySave = 'C:\EL-Test\early'
    LateSave = 'C:\EL-Test\late'
    LilyBridge = 'C:\EL-Test\LilyBridge.dll'
}
.\tests\run.ps1 @test -Output work/stock
.\tests\run.ps1 @test -Output work/hd -Archive work/build-01/LilyRuntime-SpineHD-2x.zip
python tests/verify.py --stock work/stock --hd work/hd --verification work/build-01/verification.json --out work/bindings.json
```

单独重测奥义时，运行脚本加 `-Phases special`。校验时用 `--stock-special` 和 `--hd-special` 指定两次补测的目录。对照组、高清组必须分别使用对应游戏实例。
