# /os/core/context.py
class Context:
    def __init__(self, app_path="/programs/scripts", data_path="/programs/scripts", max_logs=32):
        self.vars = {}       # Stores script variables
        self.app_path = app_path
        self.data_path = data_path
        self.config = None
        self.logs = []
        self.max_logs = max(0, int(max_logs))

    def log(self, message, level="INFO"):
        line = f"[{level}] {message}"
        if self.max_logs:
            self.logs.append(line)
            if len(self.logs) > self.max_logs:
                del self.logs[0]
        print(line)

    def log_exception(self, error, prefix="Unhandled error"):
        message = str(error)
        self.log("%s: %s" % (prefix, message), "ERROR")
        try:
            import sys
            printer = getattr(sys, "print_exception", None)
            if callable(printer):
                printer(error)
            else:
                import traceback
                traceback.print_exception(type(error), error, sys.exc_info()[2])
        except:
            pass
