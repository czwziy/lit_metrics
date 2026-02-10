import os
import re

# --- Hardcoded SOP Content ---
SOP_CONTENT = """
本文档定义了使用 `sci-skills` 进行科研工作的标准流程。

## 核心理念：项目为中心 (Project-Centric)

我们采用 **“完全自包含 (Self-Contained)”** 的项目架构。
每个研究项目都是一个独立的宇宙，拥有自己的数据、上下文和产出。

**核心原则**：
1.  **数据私有化**: 数据属于项目，不属于全局。
2.  **内部共享**: 项目内的 `data/` 目录是该项目的公共资产，供项目内的不同分支（综述、计量、基金）共享。
3.  **可移植性**: 整个项目文件夹打包即可带走，不依赖外部 `refs` 文件夹。

---

## 📂 标准项目结构

所有项目应遵循以下目录结构：

```text
projects/
└── [Project_Name]/                # 项目根目录
    ├── research_context.yaml      # [大脑] 项目上下文与配置
    ├── search_query.md            # [策略] 检索策略与记录
    │
    ├── data/                      # [资产] 项目内部共享数据
    │   ├── raw/                   # 原始数据 (如 PubMed 检索结果 CSV/JSON)
    │   ├── deduped/               # 清洗/去重后的标准数据集 (所有分支的起点)
    │   ├── screened/              # 筛选纳入的最终文献集
    │   ...
    └── outputs/                   # [产出] 根据目标分流
        ├── bibliometrics/         # 分支: 文献计量分析
        │   ├── figures/           # 图片
        │   └── report.md          # 分析报告
        ├── review/                # 分支: 综述写作
        │   ├── outline.md
        │   └── manuscript.md
        ├── proposal/              # 分支: 基金/开题
        │   └── proposal.md
        ...
```

---

## 🚀 工作流阶段

### 1. 初始化 (Initialization)
创建项目目录并初始化上下文。
```bash
mkdir projects/my_study
python .../manage.py init --name "My Study"
```

### 2. 数据构建 (Data Building)
这是项目的“地基”。
*   **检索**: 使用 `fetch-*` 工具。**关键**: 必须将结果保存或移动到 `data/raw/`。
*   **注册**: 使用 `manage.py commit` 将数据注册为 `data.raw`。
*   **去重**: 产出 `data/deduped/refs.bib`，注册为 `data.deduped`。

### 3. 价值实现 (Value Realization)
基于 `data/deduped` 或 `data/screened` 进行多维产出。

*   **路径 A (计量)**: 读取 `data.deduped` -> `summarize-literature` -> `outputs/bibliometrics/`
*   **路径 B (综述)**: 读取 `data.screened` -> `outline-generator` -> `outputs/review/`
"""

def parse_frontmatter(file_path):
    """
    Parses the YAML frontmatter from a SKILL.md file.
    Returns a dictionary with 'name' and 'description', or None if parsing fails.
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Regex to find YAML frontmatter between ---
        match = re.search(r'^---\s*\n(.*?)\n---\s*\n', content, re.DOTALL)
        if match:
            frontmatter = match.group(1)
            data = {}
            
            # Simple parsing for name and description
            name_match = re.search(r'^name:\s*(.+)$', frontmatter, re.MULTILINE)
            desc_match = re.search(r'^description:\s*(.+)$', frontmatter, re.MULTILINE | re.DOTALL)
            
            if name_match:
                data['name'] = name_match.group(1).strip()
            
            if desc_match:
                data['description'] = desc_match.group(1).strip()
                
            return data
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        return None
    return None

def generate_index():
    """
    Scans the current directory for subdirectories containing SKILL.md,
    extracts metadata, and generates SKILLS.md.
    """
    root_dir = os.path.dirname(os.path.abspath(__file__))
    skills = []
    
    print(f"Scanning for skills in: {root_dir}")

    # Iterate over subdirectories
    for item in os.listdir(root_dir):
        item_path = os.path.join(root_dir, item)
        if os.path.isdir(item_path):
            skill_file = os.path.join(item_path, 'SKILL.md')
            if os.path.isfile(skill_file):
                print(f"Found skill in: {item}")
                metadata = parse_frontmatter(skill_file)
                if metadata and 'name' in metadata:
                    rel_path = f"./{item}/SKILL.md"
                    skills.append({
                        'name': metadata['name'],
                        'description': metadata.get('description', 'No description provided.'),
                        'path': rel_path
                    })
                else:
                    print(f"Warning: Could not parse metadata for {item}")

    # Sort skills by name
    skills.sort(key=lambda x: x['name'])

    # Generate Markdown content
    md_content = "# 科研技能与工作流概览 (Sci-Skills Index)\n\n"
    
    # 1. Embed the Hardcoded SOP content
    md_content += "## 1. 科研工作流 SOP\n\n"
    md_content += SOP_CONTENT.strip()
    md_content += "\n\n---\n\n"

    # 2. Define the Global Protocol
    md_content += "## 2. 技能使用协议 (Usage Protocol)\n\n"
    md_content += "为了确保研究过程的可追溯性和透明度，在使用本目录下任何 Skill 时，**必须** 遵循以下流程：\n\n"
    md_content += "1. **自动生成报告**：每执行完一个 Skill 任务后，必须在当前项目的 `reports/` 目录下生成一个简明报告文件，命名规则为 `[skill-name]_report.md`（采用覆盖模式，保留最后一次执行记录）。\n"
    md_content += "2. **报告内容要求**：报告应包含：**执行时间**、**输入数据路径/参数**、**核心操作描述**、**产出结果摘要** 以及 **下一步建议**。\n"
    md_content += "3. **自动注册报告**：生成报告后，必须立即调用 `context-manager` 的 `commit` 命令将该报告登记到 `research_context.yaml` 中，键名建议为 `reports.[skill-name]`。\n"
    md_content += "4. **产物注册**：Skill 产生的其他核心资产（如数据文件、图表）也必须通过 `context-manager` 进行 commit 登记。\n\n"
    md_content += "---\n\n"

    # 3. List the Skills
    md_content += "## 3. 可用技能列表 (Available Skills)\n\n"
    for skill in skills:
        md_content += f"### {skill['name']}\n\n"
        md_content += f"> {skill['description']}\n\n"
        md_content += f"[查看技能详情与使用说明]({skill['path']})\n\n"
        md_content += "---\n\n"

    output_file = os.path.join(root_dir, 'SKILLS.md')
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(md_content)
        print(f"Successfully generated {output_file} incorporating internal SOP and {len(skills)} skills.")
    except Exception as e:
        print(f"Error writing output file: {e}")

if __name__ == "__main__":
    generate_index()
