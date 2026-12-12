# libs/

程序通过 pythonnet 加载这里的两个 .NET 程序集，仓库不存放二进制文件：

| 文件 | 来源 |
| --- | --- |
| `LibreHardwareMonitorLib.dll` | NuGet 包 `LibreHardwareMonitorLib` 0.9.4 |
| `HidSharp.dll` | NuGet 包 `HidSharp` 2.1.0 |

在项目根目录执行一次即可自动下载：

```bash
python fetch_libs.py
```

也可以手动下载 nupkg（本质是 zip），解压后取：

- `lib/net472/LibreHardwareMonitorLib.dll`
- `lib/net45/HidSharp.dll`

注意 `mini.py` 里这两个 DLL 的加载路径是 `libs/`，文件名不要改。
