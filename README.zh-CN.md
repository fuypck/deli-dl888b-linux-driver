# 得力 DL-888B(NEW) Linux 打印解决方案与排查记录

更新日期：2026-12-01

## 1. 目标与适用范围

本记录针对实际测试的得力 DL-888B(NEW)（自检显示 Boot 2.10、Soft 3.50、PL SET TSPL）。环境为 Kali Linux、传统 CUPS、Windows 共享打印机。标签 60 × 40 mm，8 dots/mm（203.2 DPI），画布 480 × 320 点，间隙 3 mm。

目标是在 Linux 上使用 Inkscape、gLabels 等应用进行可视化编辑与直接打印，无需 BarTender，不修改 Windows 驱动或打印机固件。本文省略实际 IP、共享名称和认证信息；占位符须按环境替换。

## 2. 最终方案

```text
Inkscape / gLabels / 标准打印应用
    ↓ PDF
CUPS + PPD
    ↓ Ghostscript（480×320 灰度图）
Pillow（二值化，1 bit/pixel）
    ↓ TSPL BITMAP（19200 字节像素数据）
deli-smb1 Backend / smbspool
    ↓ Windows RAW 共享队列
DL-888B(NEW)
```

图形队列 `Deli888B-Graphics` 是有 Filter 的普通打印队列；输出则为打印机原生 TSPL 数据，以 RAW 方式传输。`Deli888B` 是独立 RAW 调试队列，仅供已编码的打印指令使用。

## 3. 传输层

早期 USB/IP 尝试影响 Windows 正常打印，故放弃。实际使用 SMB1 共享打印；共享名称须对应正确队列。

```bash
sudo apt install cups smbclient ghostscript python3-pil
command -v smbspool
smbclient -L //<HOST> -U '<USER>' \
  --option='client min protocol=NT1' \
  --option='client max protocol=NT1'
```

独立配置 `/etc/samba/deli-printer.conf`：

```ini
[global]
    client min protocol = NT1
    client max protocol = NT1
```

自定义 Backend `/usr/lib/cups/backend/deli-smb1` 使用 `SMB_CONF_PATH` 指向该配置，读取 root 持有、权限 600 的 `/etc/cups/deli-printer.credentials`，构造带认证的 SMB `DEVICE_URI`，调用 `/usr/bin/smbspool`。Backend 权限 700。实际认证数据另行保存；SMB1 仅用于该旧设备兼容路径。

RAW 队列注册参考（共享名须 URL 编码）：

```bash
sudo lpadmin -p Deli888B -E \
  -v 'deli-smb1://<HOST>/<ENCODED_SHARE>' -m raw \
  -o auth-info-required=none
```

传统 CUPS RAW 队列及 PPD 已被标记为弃用，未来 CUPS 版本兼容性需另行验证。

## 4. 历史方案：ZPL 兼容层

基础 ZPL 文字和矩形可以打印。`^GFA`、`~DGR` / `^XG` 及早期 TSPL 测试未取得可用结果。随后使用 `^FOx,y^GBw,1,1^FS` 表示每行连续黑色像素，实心矩形、圆形等初步测试成功，并接入 CUPS 实现图形化打印。

但实际小字号中文存在笔画增粗、粘连、空心矩形等现象。导出 Ghostscript 灰度图和 Pillow 二值图，并用最近邻放大检查，确认两阶段的笔画均清晰。

进一步用不同长度的单像素横线、不同间距的线组、实心矩形及 2×2 棋盘格进行 RAW ZPL 测试。孤立横线出现空心矩形，棋盘格变成实心块，确认 `^GB` 兼容绘图行为无法保持预期的单像素几何形状。具体内部最小尺寸及实现原因未确定。

因此淘汰 ZPL 扫描线编码，仅保留原有传输和栅格化架构。

## 5. 打印机异常及恢复记录

曾误选 RAW 队列直接从 Inkscape 打印，随后出现打印速度下降、颜色极淡、走纸声音异常，Windows 原厂驱动及独立走纸也受影响。断电重启及配置工具的恢复出厂设置未立即解决。使用得力官方配置工具的打印头测试功能后，速度和浓度恢复；后续走纸异常也已恢复，具体校准操作未完整记录。固件内部状态及触发机制尚未确定。

官方工具入口：https://www.nbdeli.com/services/download/4.html

遇到异常应停止提交任务，检查自己的积压任务，使用官方工具检查状态。不要向 RAW 队列直接发送 PDF、SVG 等未转换的文档。

## 6. 原厂 PRN 分析与 TSPL 突破

通过 strings 和 xxd 检查 Windows 原厂驱动生成的 PRN：

```text
SIZE 57.5 mm, 40 mm
GAP 3 mm, 0 mm
DIRECTION 0,0
REFERENCE 0,0
OFFSET 0 mm
CLS
BITMAP 10,60,55,200,1,<11000 bytes>
BITMAP 162,268,21,24,1,<504 bytes>
PRINT 1,1
```

上面是根据可见指令整理的结构示意，非完整 PRN 字节转储；原文件尾部转储未完整确认。文件头确认文本指令使用 CRLF，BITMAP 最后一个逗号后直接跟二进制数据。宽度参数单位为字节，高度单位为点，模式为 1。实际打印验证 Pillow mode 1 的编码可直接使用（0 黑、1 白）。

最终方案采用整页单一位图块，60 字节/行 × 320 行 = 19200 字节。原厂样本的 57.5 mm 宽度与本方案的 60 mm 不同；60 mm 已通过实际测试。

### 原生位图测试

完整测试代码见 [tests/bitmap-test.py](tests/bitmap-test.py)。

```bash
python3 tests/bitmap-test.py
lp -d Deli888B -o raw /tmp/deli-tspl-test.prn
```

实际打印与预览一致，包括单像素横竖线及棋盘格，验证原生位图链路可用。

## 7. 最终 CUPS Filter

完整源码见 [filters/deli-raster-to-tspl](filters/deli-raster-to-tspl)。该转换逻辑已通过实际标签打印验证。

```bash
sudo install -o root -g root -m 755 filters/deli-raster-to-tspl /usr/lib/cups/filter/deli-raster-to-tspl
```

PPD `/etc/cups/ppd/Deli888B-Graphics.ppd` 声明 60×40 mm（170.079×113.386 PostScript points）、203 DPI、可打印区域及 Filter 关联。最终关联行：

```text
*cupsFilter2: "application/pdf application/vnd.deli-tspl 0 deli-raster-to-tspl"
```

完整 PPD 原文未取得，迁移时应从工作系统备份，不应将上述单行视为完整 PPD。队列注册参考：

```bash
sudo lpadmin -p Deli888B-Graphics -E \
  -v 'deli-smb1://<HOST>/<ENCODED_SHARE>' \
  -P /path/to/Deli888B.ppd
```

命名迁移后的实际打印结果尚未单独确认；转换算法本身已经通过验证。

## 8. 使用、迁移与卸载

在设计软件中设置 60×40 mm 页面，选择 `Deli888B-Graphics` 正常打印。原生 TSPL 方案实际标签打印成功，宋体也清晰，字号可按需要调整。gLabels 在旧图形链路已验证，最终 TSPL 版本的独立复测未记录。LibreOffice 等其他应用可通过标准打印链路接入，尚未逐一测试。

备份实际 PPD、Filter、Backend、独立 Samba 配置及队列参数，认证信息单独安全保存。

```bash
lpstat -v
lpstat -p
lpoptions -p Deli888B-Graphics -l
sudo cupstestppd /etc/cups/ppd/Deli888B-Graphics.ppd
```

传输 Backend 可独立替换。

卸载参考（确认没有其他队列引用这些文件）：

```bash
sudo lpadmin -x Deli888B-Graphics
sudo lpadmin -x Deli888B
sudo rm /usr/lib/cups/filter/deli-raster-to-tspl
sudo rm /usr/lib/cups/backend/deli-smb1
sudo rm /etc/samba/deli-printer.conf
sudo rm /etc/cups/deli-printer.credentials
```

公共依赖按需保留，备份和历史日志另行处理。

## 9. 总结

关键突破是通过中间位图检查及像素测试定位 ZPL 兼容绘图缺陷，再通过原厂 PRN 分析复现 TSPL 原生位图协议。最终只需替换编码模块，保留其余架构。

相比 Windows + BarTender，方案允许自由选择设计应用和自动化工具，Linux 侧使用开源组件，驱动逻辑简单，单页像素数据固定为 19200 字节。BarTender 的数据库、流水号等专用功能需由其他应用或脚本实现；双方资源占用未进行量化对比。当前 Windows 共享主机与打印机固件仍为外部依赖。

已验证目标尺寸下的原生位图和实际标签清晰度。多页、多份、其他尺寸、固件及发行版兼容性仍待验证；当前 Filter 的尺寸和间隙为固定参数。
