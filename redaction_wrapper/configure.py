import argparse
import json
from pathlib import Path


def generate_config(source: Path, dependency: str | None = None) -> Path:
    source = source.resolve()
    config = json.loads(source.read_text(encoding="utf-8"))
    graphs = config.get("graphs")
    if not isinstance(graphs, dict) or not graphs:
        raise ValueError("The source config must register at least one graph")

    output = source.with_name(f"{source.stem}.redacted.json")
    entrypoints = source.with_name(f"_{source.stem.replace('.', '_')}_redaction.py")
    if output.exists() or entrypoints.exists():
        raise FileExistsError(
            f"Remove generated files before regenerating: {output}, {entrypoints}"
        )

    functions = [
        "from pathlib import Path\n\nfrom redaction_wrapper.wrapper import wrap_target\n"
    ]
    for index, (graph_id, registration) in enumerate(graphs.items()):
        target = (
            registration.get("path") if isinstance(registration, dict) else registration
        )
        if not isinstance(target, str) or ":" not in target:
            raise ValueError(
                f"Graph {graph_id!r} needs a Python module/file and export"
            )
        module, export = target.rsplit(":", 1)
        if (
            not export.isidentifier()
            or not module
            or (
                not module.endswith(".py")
                and not all(p.isidentifier() for p in module.split("."))
            )
        ):
            raise ValueError(
                f"Graph {graph_id!r} needs a Python module/file and export"
            )

        name = f"make_graph_{index}"
        functions.append(
            f"def {name}():\n"
            f"    return wrap_target({target!r}, Path(__file__).parent)\n"
        )
        wrapped = f"./{entrypoints.name}:{name}"
        graphs[graph_id] = (
            {**registration, "path": wrapped}
            if isinstance(registration, dict)
            else wrapped
        )

    if dependency:
        dependencies = config.setdefault("dependencies", [])
        if dependency not in dependencies:
            dependencies.append(dependency)

    with entrypoints.open("x", encoding="utf-8") as file:
        file.write("\n\n".join(functions))
    try:
        with output.open("x", encoding="utf-8") as file:
            file.write(json.dumps(config, indent=2) + "\n")
    except OSError:
        entrypoints.unlink()
        raise
    return output


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a policy-enabled Agent Server config."
    )
    parser.add_argument("config", type=Path, help="The original langgraph.json")
    parser.add_argument(
        "--wrapper-dependency", help="Add a pinned wrapper package requirement"
    )
    args = parser.parse_args()
    print(generate_config(args.config, args.wrapper_dependency))


if __name__ == "__main__":
    main()
