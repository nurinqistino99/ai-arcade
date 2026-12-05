"""Phase 16: docker-compose.yml starts the whole arcade with one command (brief 10.1).

These tests read the file only; they do not start Docker. The live check is in DEVELOPING.md
(docker compose up, then scripts/smoke_test.py).
"""
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parent.parent
COMPOSE = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
SERVICES = COMPOSE["services"]
ARCADE = ["web", "gateway", "mystery", "kitchen", "quiz"]
ALWAYS_ON = [name for name, service in SERVICES.items() if not service.get("profiles")]


def ports_of(name):
    return [str(port) for port in SERVICES[name].get("ports", [])]


def test_one_command_starts_the_whole_system():
    for name in ARCADE + ["postgres", "redis"]:
        assert name in ALWAYS_ON, f"{name} must start with a plain 'docker compose up'"


def test_the_page_is_on_port_3100():
    assert any(port.endswith(":3100") and "3100" in port.split(":")[-2] for port in ports_of("web"))


def test_nothing_else_of_the_arcade_can_be_reached_from_outside():
    # The browser reaches only the page; the gateway, the games and the data stay inside Docker.
    for name in ["gateway", "mystery", "kitchen", "quiz", "postgres", "redis"]:
        assert ports_of(name) == [], f"{name} must not publish a port"


def test_every_published_port_is_on_this_computer_only_except_the_page():
    for name in ALWAYS_ON:
        if name != "web":
            assert all(port.startswith("127.0.0.1:") for port in ports_of(name)), name


@pytest.mark.parametrize("name", list(SERVICES))
def test_no_privileged_container_host_network_or_docker_socket(name):
    service = SERVICES[name]
    assert not service.get("privileged")
    assert service.get("network_mode") != "host"
    for option in ("pid", "ipc", "userns_mode"):
        assert service.get(option) != "host"
    for volume in service.get("volumes", []):
        source = (volume.get("source", "") if isinstance(volume, dict) else str(volume).split(":")[0])
        assert "docker.sock" not in source
        # a named volume, or a folder inside the repository (./...), never a folder elsewhere on the computer
        assert not source.startswith(("/", "~", "..")) and ":\\" not in source, f"{name} mounts {source}"


@pytest.mark.parametrize("name", ["gateway", "mystery", "kitchen", "quiz"])
def test_the_practice_model_is_the_default(name):
    assert SERVICES[name]["environment"]["LLM_PROVIDER"] == "${LLM_PROVIDER:-fake}"


@pytest.mark.parametrize("name", ARCADE)
def test_arcade_containers_give_up_extra_powers_and_have_a_health_check(name):
    service = SERVICES[name]
    assert "no-new-privileges:true" in service.get("security_opt", [])
    assert service.get("cap_drop") == ["ALL"]
    assert "healthcheck" in service


@pytest.mark.parametrize("name", ["gateway", "mystery", "kitchen", "quiz"])
def test_no_secret_is_written_in_the_compose_file(name):
    environment = SERVICES[name]["environment"]
    assert "INTERNAL_SECRET" not in environment and "JWT_SECRET" not in environment
    assert environment["INTERNAL_SECRET_FILE"].startswith("/run/arcade-keys/")


def test_the_database_and_redis_have_no_way_out_to_the_internet():
    networks = COMPOSE["networks"]
    for name in ["postgres", "redis"]:
        for network in SERVICES[name]["networks"]:
            assert networks[network].get("internal") is True, f"{name} is on {network}"


def test_the_gateway_believes_x_forwarded_for_only_from_the_page():
    web_address = SERVICES["web"]["networks"]["front"]["ipv4_address"]
    assert SERVICES["gateway"]["environment"]["TRUSTED_PROXIES"] == web_address


def test_docker_never_copies_the_env_file_or_local_data_into_an_image():
    ignored = (ROOT / ".dockerignore").read_text(encoding="utf-8").split()
    for entry in ["**/.env", "**/.env.*", "**/.venv", "**/node_modules", "**/*.db", ".git", "logs", "tools"]:
        assert entry in ignored, entry
    assert "!.env.example" not in ignored  # the image does not even need the example


@pytest.mark.parametrize("dockerfile", ["docker/python.Dockerfile", "docker/web.Dockerfile"])
def test_the_programs_in_the_images_do_not_run_as_root(dockerfile):
    lines = [line.strip() for line in (ROOT / dockerfile).read_text(encoding="utf-8").splitlines()]
    users = [line for line in lines if line.startswith("USER ")]
    assert users and users[-1] not in ("USER root", "USER 0")
