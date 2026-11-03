# Project: Skill Installation and Synchronization

## Architecture
- Target directory: `C:\Users\FRANCY\.gemini\config\skills\`
- Sources:
  - `C:\Users\FRANCY\Desktop\GameLaunchAnalyzer`
  - `C:\Users\FRANCY\Desktop\DesignerSkill`
  - `c:\Users\FRANCY\Desktop\GameDeveloperSkill`
- Each skill target in `C:\Users\FRANCY\.gemini\config\skills\<SkillName>` contains the complete synchronized file hierarchy from its source.
- Each skill target contains a valid `SKILL.md` at its root with YAML frontmatter containing `name` and `description`.
- Internal skill subdirectories (`game-developer/`, `designer/`, `scripts/`, `references/`, `commands/`, `installer/`, etc.) and all associated resources are preserved and intact.

## Feature Inventory
| # | Feature | Description | Milestone | Source |
|---|---------|-------------|-----------|--------|
| 1 | R1: Install/Update GameLaunchAnalyzer | Copy complete contents to `C:\Users\FRANCY\.gemini\config\skills\GameLaunchAnalyzer`, overwrite/sync | M1 | ORIGINAL_REQUEST.md |
| 2 | R2: Install/Update DesignerSkill | Copy complete contents to `C:\Users\FRANCY\.gemini\config\skills\DesignerSkill`, overwrite/sync | M1 | ORIGINAL_REQUEST.md |
| 3 | R3: Install/Update GameDeveloperSkill | Copy complete contents to `C:\Users\FRANCY\.gemini\config\skills\GameDeveloperSkill`, overwrite/sync | M1 | ORIGINAL_REQUEST.md |
| 4 | R4: SKILL.md Frontmatter Integrity | Ensure root `SKILL.md` with valid YAML `name` and `description` exists in each target | M1 | ORIGINAL_REQUEST.md |
| 5 | Acceptance Criteria Verification | Empirically verify file match, directory existence, synchronization, and frontmatter validation | M1 | ORIGINAL_REQUEST.md |

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| M1 | Complete Skill Installation & Synchronization | Synchronize all 3 skills to target directory, guarantee root SKILL.md with valid YAML frontmatter, preserve all resources, and verify matching | none | IN_PROGRESS |

## Interface Contracts
### Source Repositories ↔ Target Skills Directory
- `GameLaunchAnalyzer` root contains `SKILL.md` (`name: game-launch-strategist`).
- `DesignerSkill` contains `designer\SKILL.md` (`name: designer`); must also be present at `DesignerSkill\SKILL.md`.
- `GameDeveloperSkill` contains `game-developer\SKILL.md` (`name: game-developer`); must also be present at `GameDeveloperSkill\SKILL.md`.
- Frontmatter format:
  ```yaml
  ---
  name: <string>
  description: <string>
  ---
  ```

## Code Layout
- Target Skills Root: `C:\Users\FRANCY\.gemini\config\skills\`
  - `GameLaunchAnalyzer\` (full source contents, root SKILL.md)
  - `DesignerSkill\` (full source contents, root SKILL.md, designer\ subfolder)
  - `GameDeveloperSkill\` (full source contents, root SKILL.md, game-developer\ subfolder)
- State & Coordination: `c:\Users\FRANCY\Desktop\GameDeveloperSkill\.agents\teamwork\`
