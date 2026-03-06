import argparse
import json
import os
import sys
from datetime import datetime
from typing import Any, Optional

TASKS_FILE = "tasks.json"


# Rust brainrot
class Result:
    def __init__(self, err: Optional[str], val: Any) -> None:
        self.err = err
        self.val = val

    def unwrap(self) -> Any:
        if self.err:
            raise Exception(f"Called unwrap() on Err variant: {self.err}")
        return self.val


class Task:
    def __init__(
        self, content: str, complete: bool = False, due: Optional[datetime] = None
    ) -> None:
        self.complete = complete
        self.content = content
        self.due = due

    @staticmethod
    def try_from(o: object) -> Result:
        if not isinstance(o, dict):
            return Result(
                f"Task does not implement From for objects of class {o.__class__}", None
            )
        key: str | None = None
        try:
            content = o["content"]
            complete = o["complete"]
            due_date = datetime.fromisoformat(o["due_date"]) if o["due_date"] else None
            return Result(None, Task(content, complete, due_date))
        except KeyError:
            return Result(f"Expected key {key} but did not find in {o}", None)
        except Exception as e:
            return Result(f"Error: {e=}", None)


class TaskEncoder(json.JSONEncoder):
    def default(self, o: object):
        if isinstance(o, Task):
            return {
                "content": o.content,
                "complete": o.complete,
                "due_date": o.due if not o.due else o.due.isoformat(),
            }
        # Let the base class default method raise the TypeError
        return super().default(o)


def read_tasks() -> dict[int, Task]:
    if not os.path.exists(TASKS_FILE):
        return {}
    with open(TASKS_FILE, "r") as f:
        data = json.load(f)
        out = {}
        for i in data.keys():
            out[int(i)] = Task.try_from(data[i]).unwrap()
        return out


def write_tasks(tasks: dict[int, Task]):
    with open(TASKS_FILE, "w") as f:
        json.dump(tasks, f, indent=2, cls=TaskEncoder)


def parse_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M")
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"Invalid date format: {value}, expected 'YYYY-MM-DD H:M'"
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "task",
        type=str,
        nargs="?",
        help="Task to add",
    )
    parser.add_argument(
        "--due-date", type=parse_date, help="Optional date in 'YYYY-MM-DD H:M' format"
    )
    parser.add_argument(
        "-c",
        "--complete",
        type=int,
        help="Mark a task as complete by ID",
        metavar="<ID>",
    )
    parser.add_argument(
        "-d",
        "--delete",
        type=int,
        help="Delete a task by ID",
        metavar="<ID>",
    )
    parser.add_argument(
        "-l",
        "--list",
        help="List all tasks",
        action="store_true",
    )

    if len(sys.argv) == 1:
        parser.print_help(sys.stderr)
        sys.exit(1)

    return parser.parse_args()


def check_id(id: int):
    if id < 0:
        print(
            f"[ERROR] ID was {id}, but ID must be a positive integer.", file=sys.stderr
        )
        sys.exit(1)


def handle_args(args: argparse.Namespace):
    # Instead of checking for args.complete, check for None
    # because user could pass 0 for example.
    if args.complete is not None:
        task_id = args.complete
        check_id(task_id)

        tasks = read_tasks()
        if tasks.get(task_id) is not None:
            tasks[task_id].complete = True

        write_tasks(tasks)

    elif args.delete is not None:
        task_id = args.delete
        check_id(task_id)

        tasks = read_tasks()
        if tasks.pop(task_id, None) is None:
            print(f"[WARN] No task with ID {task_id}!")
        write_tasks(tasks)

    # Is always bool
    elif args.list:
        tasks = read_tasks()
        for task in tasks.values():
            print("==== TASK ====")
            print(
                f"Complete: {task.complete}, \nContent: {task.content}, \nDue: {task.due}\n"
            )

    elif args.due_date is not None:
        if args.task is None:
            print("[ERROR] Due date found but no task given", file=sys.stderr)
            sys.exit(1)
        tasks = read_tasks()
        next_id = 0
        while next_id in tasks.keys():
            next_id += 1
        tasks[next_id] = Task(args.task, False, args.due_date)
        write_tasks(tasks)

    elif args.task is not None:
        tasks = read_tasks()
        next_id = 0
        while next_id in tasks.keys():
            next_id += 1
        tasks[next_id] = Task(args.task, False, None)
        write_tasks(tasks)


def main() -> None:
    args = parse_args()

    handle_args(args)


if __name__ == "__main__":
    main()
