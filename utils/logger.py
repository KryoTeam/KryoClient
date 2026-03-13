class Logger:
    def __init__(self, callback):
        self.callback = callback

    def __call__(self, text):
        self.callback(text)