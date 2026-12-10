from ..ui import step_header, success, info


def run(config: dict) -> dict:
    step_header(1, "Routing Intelligence Model", total=7)

    info("Downloading/verifying routing classifier — this runs once")

    import laya

    laya.load()

    success("Routing intelligence classifier ready")
    return config
