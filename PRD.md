# Product Requirements Document (PRD): CleanSweep File Organizer

## 1. Product Overview
**CleanSweep** is a desktop utility designed to transform cluttered directories (like "Downloads" or "Desktop") into organized, categorized subfolders. It provides a safe, visual interface for users to manage their file system without technical expertise.

* **Objective:** To provide a risk-free, GUI-based file management tool.
* **Target Users:** Non-technical users, students, and professionals with high file turnover.
* **Key Value Proposition:** A "Dry-Run" (Preview) mode that ensures users are comfortable with changes before any files are physically moved.

---

## 2. UX / UI Design (Tkinter)
The application follows a **Vertical Flow** pattern, guiding the user from selection to execution.

### Layout Components
* **Header Section:** * `Label`: "Target Directory"
    * `Entry`: Read-only path display.
    * `Button`: "Browse" (triggers `filedialog`).
* **Configuration Frame (LabelFrame):**
    * `Checkboxes`: Images, Videos, Documents, Audio, Archives.
    * `Dropdown (Combobox)`: Conflict Strategy (Rename, Skip, Overwrite).
* **Action Row:**
    * `Button`: "Preview Changes" (Blue style).
    * `Button`: "Organize Now" (Green style).
* **Console/Log Area:**
    * `ScrolledText`: A large, black-background text area for real-time operation logs.

### User Flow
1.  **Select Folder:** User picks a source directory.
2.  **Toggle Categories:** User chooses which types to move.
3.  **Preview:** User clicks "Preview" to see a "Mock Move" in the logs.
4.  **Execute:** User clicks "Organize" to commit changes.

---

## 3. Functional Requirements

| ID | Feature | Description |
| :--- | :--- | :--- |
| **FR-01** | **File Discovery** | Recursively or flat-scan the directory using `pathlib`. |
| **FR-02** | **Categorization** | Map extensions (e.g., `.docx`, `.pdf`) to category folders. |
| **FR-03** | **Conflict Management** | Handle existing files via `Rename` (file_1.txt), `Skip`, or `Overwrite`. |
| **FR-04** | **Dry-Run Mode** | Simulate moves; log results without calling `shutil.move`. |
| **FR-05** | **UI Logging** | Redirect standard Python `logging` to the Tkinter Text widget. |
| **FR-06** | **Folder Isolation** | Do not move files that are already inside a category subfolder. |

---

## 4. Technical Architecture
The app follows a **Layered Architecture** to separate UI concerns from file system operations.

### Layers
1.  **Presentation Layer (`app_gui.py`):** Tkinter frames, widget event bindings, and UI updates.
2.  **Service Layer (`organizer.py`):** The engine that determines destination paths and handles business logic.
3.  **Data/IO Layer (`file_utils.py`):** Low-level `shutil` and `pathlib` calls.

### Suggested File Structure
```text
CleanSweep/
├── src/
│   ├── main.py                # Entry point
│   ├── ui/
│   │   └── app_gui.py         # Tkinter Window logic
│   ├── core/
│   │   ├── organizer.py       # Sorting logic & Dry-Run
│   │   └── constants.py       # Extension mappings
│   └── utils/
│       ├── file_ops.py        # Shutil wrappers
│       └── logger.py          # Custom Tkinter Log Handler
├── tests/
└── requirements.txt