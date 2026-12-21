# Tonga-AllPages 1.0 源码复现

修复原版服务器浏览器只读取第一页、部分房间无法显示或搜索的问题。pages.c 实现逐页请求、按房间 ID 去重和结果合并，src/build.py 将编译模块接入原版启动器的副本。

## 输入与环境

Windows x64、Python 3.11、PATH 中的 clang 和 lld-link。要生成与发布版完全一致的文件，使用 LLVM/Clang 18.1.8。

需要自行提供未修改的原版 TongaLauncher.exe，其 SHA-256 必须为

~~~text
09bea5a42bd9fda84d679d144942b05a3ad4a9b33745450daa3c60a9d326232f
~~~

## 构建

在本目录执行，替换原版文件路径。

~~~text
python -B build.py --original-launcher "D:\Tonga\TongaLauncher.exe"
~~~

输出为 _build/release/TongaLauncher.exe。输入文件只读，输出目录已存在时停止，可用 --output 指定新目录。脚本会强制校验产物与发布版的 SHA-256 一致。

~~~text
2abc43eeaaeb2f79d20fd73b340d9b269a387bdd719e89f29b964770d8bced21
~~~

## 离线回归

先安装仿真依赖，再在构建时追加 --test。

~~~text
python -m pip install unicorn==2.1.4
python -B build.py --original-launcher "D:\Tonga\TongaLauncher.exe" --output "_build\with-tests" --test
~~~

测试使用模拟网络回应覆盖分页、去重、空列表、异常响应及页数上限。不会启动 Tonga 或游戏，也不需要账号和实时服务器列表。src/test_release.py 的 --live 为可选公开接口回放，不属于默认构建。

## 边界

提供的是分页修复模块及生成脚本，原版启动器本体由使用者提供。输出副本的原版签名不再有效。这里的验证包括文件一致性和离线仿真，不能替代实际界面刷新、点击加入和游戏联机验证。
