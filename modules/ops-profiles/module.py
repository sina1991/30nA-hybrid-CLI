from modules.ops_snapshot import read_section


def run(data):
    return read_section("profiles", data)
