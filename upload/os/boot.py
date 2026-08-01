import sys
try:
    import gc
except:
    gc = None

from core.storage.sdcard import mount_boot_sd
from core.storage.config import load_main_config, get_config_path
from core.context import Context
from core.executor import Executor
from core.loaders.module_loader import (
    ensure_custom_driver_dir,
    ensure_custom_module_dir,
    ensure_dir_tree,
    dir_exists,
    load_builtin_modules,
    load_custom_drivers,
    load_custom_modules
)
INTERNAL_PROGRAMS_DIR = "/programs"
INTERNAL_SCRIPT_DIR = INTERNAL_PROGRAMS_DIR + "/scripts"
INTERNAL_DRIVER_DIR = INTERNAL_PROGRAMS_DIR + "/drivers"
INTERNAL_MODULE_DIR = INTERNAL_PROGRAMS_DIR + "/modules"
def tune_gc():
    if gc is None or not hasattr(gc, "collect"):
        return

    try:
        gc.collect()
    except:
        pass

    if hasattr(gc, "threshold") and hasattr(gc, "mem_free") and hasattr(gc, "mem_alloc"):
        try:
            gc.threshold(gc.mem_free() // 4 + gc.mem_alloc())
        except:
            pass


def config_with_path(config, section, path):
    result = dict(config)
    current = config.get(section, {})
    result[section] = dict(current) if isinstance(current, dict) else {}
    result[section]["path"] = path
    return result


def boot():
    ctx = Context()
    executor = Executor(ctx)
    ctx.executor = executor
    config_path = get_config_path()
    config_dir = config_path.rsplit("/", 1)[0] if "/" in config_path else "."
    boot_target = config_dir + "/boot.fl"

    try:
        config = load_main_config(ctx)
        storage_root = mount_boot_sd(ctx, config)
        ctx.programs_path = INTERNAL_PROGRAMS_DIR
        ctx.sd_path = storage_root

        ensure_dir_tree(INTERNAL_SCRIPT_DIR)
        internal_driver_config = config_with_path(config, "drivers", INTERNAL_DRIVER_DIR)
        internal_module_config = config_with_path(config, "modules", INTERNAL_MODULE_DIR)
        ensure_custom_driver_dir(internal_driver_config)
        ensure_custom_module_dir(internal_module_config)
        tune_gc()

        load_builtin_modules(executor, ctx)
        internal_drivers = load_custom_drivers(executor, ctx, internal_driver_config)
        ctx.log("Loaded internal drivers: %s" % ", ".join(internal_drivers))
        tune_gc()

        internal_modules = load_custom_modules(executor, ctx, internal_module_config)
        ctx.log("Loaded internal modules: %s" % ", ".join(internal_modules))
        tune_gc()

        if storage_root:
            sd_drivers = storage_root + "/drivers"
            if dir_exists(sd_drivers):
                external_config = config_with_path(config, "drivers", sd_drivers)
                loaded = load_custom_drivers(executor, ctx, external_config)
                ctx.log("Loaded SD drivers: %s" % ", ".join(loaded))
                tune_gc()

            sd_modules = storage_root + "/modules"
            if dir_exists(sd_modules):
                external_config = config_with_path(config, "modules", sd_modules)
                loaded = load_custom_modules(executor, ctx, external_config)
                ctx.log("Loaded SD modules: %s" % ", ".join(loaded))
                tune_gc()

        executor.execute_script(boot_target)
        executor.trigger_event("system", "start")
    except Exception as e:
        ctx.log_exception(e, "Boot failure for %s" % boot_target)

    return ctx


CONTEXT = boot()
