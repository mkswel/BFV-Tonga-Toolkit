# Longa BFV 0.2.1 源码复现

对应好友联机整合包里的 LongaLAN.exe。七份 C# 文件保持原样，包括界面、查房、广播、网络组件管理和测试。新加的 build.py 负责参数处理、编译与验证。

## 所需文件与环境

- Windows 10/11 x64、Python 3.11、.NET Framework 4.8。
- .NET Framework 的 csc.exe。默认从 Windows 目录查找 Framework64/v4.0.30319/csc.exe，可用 --compiler 指定其他位置。
- 从 [Longa 0.2.1 发布包](https://github.com/mkswel/Tonga-fix-2026/releases/download/v2026.12.18/Longa-BFV-0.2.1.zip)解压出的完整 engine 文件夹。不要使用其他版本的 sing-box。

发布版 LongaLAN.exe 的 SHA-256 为

~~~text
e161ce028add0cd0a31d97e72667d0f1106be3b49d944dfbea35c4e922d9b9e4
~~~

sing-box.exe 的 SHA-256 必须为

~~~text
3b05bed4dcbfcaf2cea3de786486d8bcc0354582b104a31db67c3a7c27ff9b2c
~~~

## 构建

在本目录执行，按实际位置修改 engine 参数。

~~~text
python -B build.py --engine-dir "D:\Longa-BFV-0.2.1\engine"
~~~

输出到 _build/release，包括 LongaLAN.exe、LongaTests.exe 和 engine。脚本自动运行原有测试及隐藏窗口预览。输出目录已存在时会停止，可使用 --output 指定新目录，保留先前结果。

网络测试只在本机回环地址收发，不需要启动游戏、登录账号或连接另一台电脑。界面预览会读取本机网卡和现有 TONGA 状态，图片保存到 _build/work，不修改游戏配置。

## 验证边界

旧版 C# 编译器会生成新时间戳和模块标识，因此重新编译的 EXE 哈希可以与上面的发布版参考值不同。构建记录位于 _build/build-result.json。

原版测试包含配置检查、日志状态解析、查房逻辑和 32 次 UDP 回环收发。通过测试无法替代两台电脑实际进入地图的验证，当前好友加入失败仍待排查。
