"""
Docket — Demo SaaS Task Manager API
A simple project/task management API used to demo Gecko's MCP Generator.

Run: uvicorn main:app --port 8080 --reload
Spec: http://localhost:8080/openapi.json
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
import uuid

app = FastAPI(
    title="Docket",
    description="Simple project and task management API. Create projects, manage tasks, track progress.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── In-memory storage (demo only) ───────────────────────────────────────────

projects: dict = {}
tasks: dict = {}


# ─── Models ──────────────────────────────────────────────────────────────────

class ProjectCreate(BaseModel):
    name: str = Field(..., description="Name of the project", example="Q1 Marketing Campaign")
    description: Optional[str] = Field(None, description="What this project is about", example="All tasks for Q1 marketing push")

class ProjectOut(BaseModel):
    id: str
    name: str
    description: Optional[str]
    task_count: int
    created_at: str

class TaskCreate(BaseModel):
    title: str = Field(..., description="Short title of the task", example="Write blog post about GEO")
    description: Optional[str] = Field(None, description="More detail about the task")
    assignee: Optional[str] = Field(None, description="Person responsible for this task", example="alice@company.com")
    due_date: Optional[str] = Field(None, description="Due date in YYYY-MM-DD format", example="2026-03-01")

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    assignee: Optional[str] = None
    due_date: Optional[str] = None
    completed: Optional[bool] = None

class TaskOut(BaseModel):
    id: str
    project_id: str
    title: str
    description: Optional[str]
    assignee: Optional[str]
    due_date: Optional[str]
    completed: bool
    created_at: str


# ─── Projects ─────────────────────────────────────────────────────────────────

@app.post("/projects", response_model=ProjectOut, summary="Create a project", tags=["Projects"])
def create_project(body: ProjectCreate):
    """Create a new project. Returns the created project with its ID."""
    pid = str(uuid.uuid4())
    project = {
        "id": pid,
        "name": body.name,
        "description": body.description,
        "created_at": datetime.utcnow().isoformat(),
    }
    projects[pid] = project
    return {**project, "task_count": 0}


@app.get("/projects", response_model=List[ProjectOut], summary="List all projects", tags=["Projects"])
def list_projects():
    """Return all projects with their task counts."""
    result = []
    for p in projects.values():
        count = sum(1 for t in tasks.values() if t["project_id"] == p["id"])
        result.append({**p, "task_count": count})
    return result


@app.get("/projects/{project_id}", response_model=ProjectOut, summary="Get a project", tags=["Projects"])
def get_project(project_id: str):
    """Get a single project by ID."""
    p = projects.get(project_id)
    if not p:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")
    count = sum(1 for t in tasks.values() if t["project_id"] == project_id)
    return {**p, "task_count": count}


@app.delete("/projects/{project_id}", summary="Delete a project", tags=["Projects"])
def delete_project(project_id: str):
    """Delete a project and all its tasks."""
    if project_id not in projects:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")
    del projects[project_id]
    to_delete = [tid for tid, t in tasks.items() if t["project_id"] == project_id]
    for tid in to_delete:
        del tasks[tid]
    return {"message": f"Project deleted. {len(to_delete)} tasks also removed."}


# ─── Tasks ────────────────────────────────────────────────────────────────────

@app.post("/projects/{project_id}/tasks", response_model=TaskOut, summary="Create a task", tags=["Tasks"])
def create_task(project_id: str, body: TaskCreate):
    """Create a new task inside a project."""
    if project_id not in projects:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")
    tid = str(uuid.uuid4())
    task = {
        "id": tid,
        "project_id": project_id,
        "title": body.title,
        "description": body.description,
        "assignee": body.assignee,
        "due_date": body.due_date,
        "completed": False,
        "created_at": datetime.utcnow().isoformat(),
    }
    tasks[tid] = task
    return task


@app.get("/projects/{project_id}/tasks", response_model=List[TaskOut], summary="List tasks in a project", tags=["Tasks"])
def list_tasks(project_id: str, completed: Optional[bool] = None):
    """List all tasks in a project. Optionally filter by completed status."""
    if project_id not in projects:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")
    result = [t for t in tasks.values() if t["project_id"] == project_id]
    if completed is not None:
        result = [t for t in result if t["completed"] == completed]
    return result


@app.patch("/tasks/{task_id}", response_model=TaskOut, summary="Update a task", tags=["Tasks"])
def update_task(task_id: str, body: TaskUpdate):
    """Update a task. Use completed=true to mark it done."""
    task = tasks.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found")
    updates = body.model_dump(exclude_unset=True)
    task.update(updates)
    return task


@app.delete("/tasks/{task_id}", summary="Delete a task", tags=["Tasks"])
def delete_task(task_id: str):
    """Delete a task by ID."""
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail=f"Task '{task_id}' not found")
    del tasks[task_id]
    return {"message": "Task deleted"}


# ─── Health ───────────────────────────────────────────────────────────────────

@app.get("/health", include_in_schema=False)
def health():
    return {"status": "ok", "service": "docket"}
