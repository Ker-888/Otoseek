# -*- coding: utf-8 -*-
# PyInstaller 的版本资源文件（--version-file version_info.py）。
#
# 只影响 Windows 下打出来的 exe：资源管理器「属性 -> 详细信息」里的
# 公司 / 产品名 / 版本号来自这里。不填的话那几栏全是空白，看起来像个
# 来路不明的程序（注意：它不能替代代码签名，SmartScreen 仍会提示未知发布者）。
#
# PyInstaller 是把这个文件当「单个表达式」eval 的：不能写 import、不能写
# 文档字符串、也不能依赖 __file__ / 当前工作目录。所以下面全是字面量。
#
# 改版本号时两处一起改：本文件的 filevers / prodvers / FileVersion /
# ProductVersion，以及 config/settings.py 里的 APP_VERSION。
VSVersionInfo(
    ffi=FixedFileInfo(
        filevers=(1, 0, 0, 0),
        prodvers=(1, 0, 0, 0),
        mask=0x3F,
        flags=0x0,
        OS=0x40004,          # VOS_NT_WINDOWS32
        fileType=0x1,        # VFT_APP
        subtype=0x0,
        date=(0, 0),
    ),
    kids=[
        StringFileInfo([
            StringTable(
                "080404B0",   # 简体中文 / Unicode
                [
                    StringStruct("CompanyName", "Otoseek"),
                    StringStruct("FileDescription", "Otoseek 媒体播放器"),
                    StringStruct("FileVersion", "1.0.0.0"),
                    StringStruct("InternalName", "Otoseek"),
                    StringStruct("OriginalFilename", "Otoseek.exe"),
                    StringStruct("ProductName", "Otoseek"),
                    StringStruct("ProductVersion", "1.0.0.0"),
                ],
            )
        ]),
        VarFileInfo([VarStruct("Translation", [0x0804, 1200])]),
    ],
)
