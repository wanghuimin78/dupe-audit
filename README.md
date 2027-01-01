# dupe-audit

整理一套题的数据时，`01.out` 和 `02.out` 都是 `7`，这很正常。要是两份 `.in` 也一模一样，就值得回头看看，是不是复制完忘了改。

我把这个检查做成了一个 Python 脚本。它只列出可能重复的文件，**不会改动扫描的目录**。

## 拿仓库里的三组加法试试

[下载 ZIP](https://github.com/wanghuimin78/dupe-audit/archive/refs/heads/main.zip) 解压，在 `dupe_audit.py` 所在的目录运行。用 Python 3.10 或更高版本就行，不用装包。

```bash
python -B dupe_audit.py --inputs-only oi-cases
```

[这三组数据](oi-cases)的答案都是 7。报告里 `input_paths` 是 3，`groups` 里只有一组。

| 文件 | 输入 | 为什么 |
| --- | --- | --- |
| [01.in](oi-cases/01.in) | `3 4` | 和 02 放在同一组 |
| [02.in](oi-cases/02.in) | `3 4` | 连空格和换行都相同 |
| [03.in](oi-cases/03.in) | `4 3` | 顺序变了，文件内容也变了 |

加法里交换两个数当然没区别，但如果题目求的是 `a - b`，交换顺序恰好能测出一种错误。所以这个脚本只看文件内容，连空格和换行方式也参与比较。

## 换成自己的数据

把 `oi-cases` 换成**一道题**的数据目录。脚本会递归找小写的 `.in` 文件。一次把整场比赛都扫进去，很可能会把不同题里恰好相同的输入放在一起。

```bash
python -B dupe_audit.py --inputs-only "my cases"
```

先看 `errors` 和 `skipped`，再看 `groups` 里的 `files`。如果 `input_paths` 为 0，先检查路径和扩展名。想核对每份输入能不能算出对应的答案，可以接着用 [sample-lab](https://github.com/wanghuimin78/sample-lab)。

去掉 `--inputs-only` 也能查普通文件。运行 `python -B dupe_audit.py examples`，会发现 [a.txt](examples/a.txt) 和 [b.txt](examples/b.txt) 都写着 `moon`。[c.txt](examples/c.txt) 一样长，内容是 `star`，所以没被列出来。

<details>
<summary>怎么判断重复，怎么接进自动检查</summary>

脚本先看大小，只给大小相同的候选文件分块计算 SHA-256，每块 1 MiB。大小和摘要都相同就列为一组，没有再逐字节核实。两份备份即便内容相同也可能都要留着。

同一文件的硬链接只算一份，别名记在 `hardlinks` 里。`input_paths` 按路径计数，包含硬链接别名。符号链接、Windows 重解析点和特殊文件会跳过。报告以 JSON 写到标准输出。

```bash
python -B dupe_audit.py --inputs-only --fail-on-duplicates oi-cases
```

示例会返回 `3`。去掉 `--fail-on-duplicates`，找到重复项也会返回 `0`。读文件出错优先返回 `1`，参数错误返回 `2`。

请在可信、稳定的本地目录使用，避免路径经过链接。扫描时别移动或改写文件。脚本会核对文件标识、大小和修改时间，但仍有可能遇到并发替换。文件系统需要提供可靠的文件编号，索引和报告会占用内存。

运行 `python -B -m unittest -v` 可以在项目目录自测。目录需可写。系统不允许创建链接时，相关实测会跳过，模拟测试照常运行。[查看自动测试](https://github.com/wanghuimin78/dupe-audit/actions/workflows/check.yml)

</details>

[反馈问题](https://github.com/wanghuimin78/dupe-audit/issues)时，最好用两三个小文件复现。完整报告里会有本地路径，记得隐去个人信息。

作者 [bias_concrete](https://github.com/wanghuimin78) · [MIT](LICENSE) · 代码、测试和文档使用了 AI 辅助。
