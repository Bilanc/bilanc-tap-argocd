"""tap-argocd: Argo CD applications and sync history."""
from singer import get_logger, utils

from tap_argocd.discover import discover
from tap_argocd.nango import resolve_config
from tap_argocd.sync import sync

REQUIRED_CONFIG_KEYS = ["start_date"]
LOGGER = get_logger()


@utils.handle_top_exception(LOGGER)
def main():
    args = utils.parse_args(REQUIRED_CONFIG_KEYS)
    config = resolve_config(args.config)
    if args.discover:
        discover(config).dump()
    else:
        sync(config, args.state, args.catalog or discover(config))


if __name__ == "__main__":
    main()
