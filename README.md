# dupe-audit · 本地重复文件核查

[![自动测试](https://github.com/wanghuimin78/dupe-audit/actions/workflows/check.yml/badge.svg?branch=main)](https://github.com/wanghuimin78/dupe-audit/actions/workflows/check.yml)

整理 OI 测试数据、照片或备份前，先找出大小和 SHA-256 摘要都相同的文件。**只读扫描，输出 JSON 报告，不删除、移动或修改文件。**

**Python 3.10+ · 无第三方依赖**　[下载 ZIP](https://github.com/wanghuimin78/dupe-audit/archive/refs/heads/main.zip) · [查看示例文件](examples)

## 给 OI 题目查重

出题时，多个输入得到相同答案很常见。用 `--inputs-only` 只比较输入，找出可能重复的测试点。解压后，在包含 `dupe_audit.py` 的目录打开终端。

```bash
python -B dupe_audit.py --inputs-only oi-cases
```

打开[加法样例](oi-cases)对照结果。三个答案都是 7，报告中的 `input_paths` 为 3，`groups` 只有一组。

| 测试点 | 输入 | 如何判断 |
| --- | --- | --- |
| 01 | `3 4` | 与 02 的输入逐字节相同 |
| 02 | `3 4` | 复核是否误复制，必要时补一组边界数据 |
| 03 | `4 3` | 同样输出 7，输入顺序不同，不归入重复组 |

将 `oi-cases` 换成**同一道题**的数据目录，例如 [训练营第一题](https://github.com/wanghuimin78/code/tree/main/problems/01-prefix/cases) 下载后的本地路径。工具递归比较所有小写 `.in` 文件，空格、换行方式都参与比较。`input_paths` 统计匹配的普通文件路径数，包含硬链接别名。若为 0，请检查目录和扩展名。

若希望自动检查在发现重复组时失败，增加 `--fail-on-duplicates`。此时发现重复组返回 3，读取错误优先返回 1。默认模式仍只报告。查重不会检查答案是否正确，若要逐组运行程序，可用 [sample-lab](https://github.com/wanghuimin78/sample-lab#readme)。

## 检查任意类型文件

解压后，在包含 `dupe_audit.py` 的目录打开终端，运行

```bash
python -B dupe_audit.py examples
```

在终端输出的 `groups` 中，你会看到 `a.txt` 和 `b.txt` 同组。它们都写着 `moon`。同样长的 `c.txt` 写的是 `star`，所以没有被列入。

## 扫描自己的目录

把引号里的路径换成你要检查的本地文件夹。扫描期间请暂停对该目录的写入。

```bash
python -B dupe_audit.py "D:\My Photos"
```

| 查看字段 | 怎么判断 |
| --- | --- |
| `errors` 和 `skipped` | 先确认哪些文件出错或被跳过。空的候选列表不能说明这些文件没有重复。 |
| `groups` | 逐组查看 `files` 中的路径，核对内容和用途。 |
| `hardlinks` | 多个路径指向同一文件，别把它们算成多份独立副本。 |

## 倡议 · 先核对，再整理

即使内容相同，备份也可能有保留价值。请先确认备份完整，避免根据报告批量删除。欢迎用虚构文件名在 [Issues](https://github.com/wanghuimin78/dupe-audit/issues) 分享可复现的问题，别直接贴含私人路径的完整报告。

## 设计和限制

JSON 仅写到标准输出，Unicode 文件名可能显示为转义序列。

递归枚举普通文件，按设备号和文件编号合并硬链接，hardlinks 列出别名和首个路径。按字节数分组，仅对同大小的多个独立文件按 1 MiB 分块计算 SHA-256。groups 给出每个文件的大小、共同摘要和路径。哈希相同仍需人工复核，未逐字节确认。

skipped 列出跳过的符号链接、Windows 重解析点和特殊文件。errors 记录权限、读取或文件身份错误，其他路径继续处理。默认退出码 0 表示无已记录错误（仍需检查跳过项），1 表示报告不完整，2 表示参数错误。

只用于可信、稳定的本地目录，调用路径的上级也应无链接。哈希前后检查文件身份、大小和修改时间，无法排除并发替换或链接竞态。文件系统需支持可靠文件编号。索引和报告占用内存随文件数增长，报告含路径，请谨慎分享。权限错误有模拟测试。若本地权限不允许创建硬链接或符号链接，对应的实测会跳过，仍会运行模拟检查。

## 测试和许可

在项目根目录运行 `python -B -m unittest -v`。单元测试和命令行集成测试只使用项目内自动创建、清理的临时数据，需要项目目录可写。

代码、测试和文档有 AI 辅助。采用 MIT 许可，详见 [LICENSE](LICENSE)。测试覆盖有限，发布前请复核。

