# 手写笔记生成器

把打字的内容变成手写样子的笔记，在浏览器里调，只在本机运行，不联网。

- 10 种字迹，也能导入自己的字体；好看、工整、连笔、越写越乱、涂改都能调
- 支持公式、表格、下划线、划掉、补字、旁注
- 原稿、扫描、拍照三种效果；多种纸、格线、桌面
- 每页可以用不同的纸，放入多张图片或 PDF，划定写字区，或拖一个框单独加字
- 导出 PDF、JPG、PNG、矢量 PDF、激光打印专用 PDF

## 运行

需要 Linux、Python 3、numpy、pycairo、Pillow；导入 PDF 还需要 poppler。Arch 上：

```bash
sudo pacman -S python-numpy python-cairo python-pillow poppler
```

```bash
./启动.sh
```

第一次用到的字要现算笔画，会慢一些；可以先运行 `python3 engine/warm.py` 一次算好常用字。

## 字体

仓库只带小赖字体（`fonts/`，SIL OFL 1.1，见 `fonts/OFL.txt`）。楷体、仿宋、等线、Segoe 等要用你电脑上自己的，放进 `~/.local/share/fonts` 即可；没有就自动换成小赖，各种字迹之间的差别会变小。

## 说明

导出的文件属性里（激光打印专用 PDF 也有）会写明是电脑生成的。适合做示范、排版和装饰，请不要用来冒充必须亲手写的作业或文件。
更多用法见[使用说明](使用说明.md)和程序里的范例“写法说明”。
