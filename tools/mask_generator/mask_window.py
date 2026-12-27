# The mask generator's window (issue 565): shows the questions of mask_generator.py, its messages and the picture of P over N.
# Tkinter, which comes with FreeCAD's Python. The work runs in a second thread; the two talk through queues, so the window
# stays alive while FreeCAD builds.

import os
import queue
import threading
import tkinter as tk
import traceback
from tkinter import filedialog, ttk

import mask_frame
import mask_generator as M
import mask_library as L
import mask_picture
import pi_link

Colors = {"note": "#222222", "warn": "#994F00", "refuse": "#AA3377", "ask": "#004488"}        # Paul Tol, dark on white


class WindowUi:
    """The questions, as seen by the work thread. Every question waits for the window's answer."""

    def __init__(self, window):
        self.Window = window

    def _Wait(self, *question):
        if self.Window.Closed:                                       # the one None in Answers may have been taken already
            raise M.Cancelled()
        self.Window.Inbox.put(question)
        answer = self.Window.Answers.get()
        if answer is None:
            raise M.Cancelled()
        return answer

    def Say(self, text, level="note"):
        self.Window.Inbox.put(("say", text, level))

    def Busy(self, text):
        self.Window.Inbox.put(("busy", text))

    def Show(self, scene, path):
        self.Window.Inbox.put(("show", scene))

    def Ask(self, key, question, options):
        return self._Wait("ask", question, options)

    def AskText(self, key, question, default, check):
        problem = ""
        while True:
            value, problem = check(self._Wait("text", question, default, problem))
            if not problem:
                return value

    def AskFiles(self, key, question):
        return self._Wait("files", question)


class Window:
    def __init__(self, options, root=None):
        self.Options, self.Inbox, self.Answers = options, queue.Queue(), queue.Queue()
        self.Root = root or tk.Tk()
        self.Root.title("Mask generator")
        self.Root.geometry("1180x760")
        self.Root.protocol("WM_DELETE_WINDOW", self.Close)
        style = ttk.Style(self.Root)
        style.configure("TButton", padding=6)
        left = ttk.Frame(self.Root, padding=10)
        left.pack(side="left", fill="both", expand=True)
        self.Canvas = tk.Canvas(self.Root, width=560, background="white", highlightthickness=0)
        self.Canvas.pack(side="right", fill="both", expand=True)
        self.Canvas.bind("<Configure>", lambda e: self.Paint())
        self.Asking = ttk.Frame(left)
        self.Asking.pack(side="bottom", fill="x", pady=(10, 0))
        bar = ttk.Scrollbar(left)
        bar.pack(side="right", fill="y")
        self.Log = tk.Text(left, wrap="word", width=70, state="disabled", font=("Segoe UI", 10), relief="flat", yscrollcommand=bar.set)
        self.Log.pack(side="left", fill="both", expand=True)
        bar.config(command=self.Log.yview)
        for level, color in Colors.items():
            self.Log.tag_configure(level, foreground=color, font=("Segoe UI", 10, "bold" if level != "note" else "normal"),
                                   spacing3=2)
        self.Scene = self.Thread = None
        self.Waiting = self.Warned = self.Closed = False
        self.Folder = ""
        self.Files = (options.p, options.n, options.name)
        M.Running.clear()
        pi_link.Stopped.clear()
        self.Start()
        self.Root.after(50, self.Poll)

    # ---- the work thread
    def Start(self):
        self.Scene = None
        self.Paint()
        files, self.Files = self.Files, ([], [], "")                 # files from the command line count for the first set only
        self.Thread = threading.Thread(target=self.Work, args=files, daemon=True)
        self.Thread.start()

    def Work(self, pFiles, nFiles, name):
        ui = WindowUi(self)
        library = pi = None
        saved = []                                                   # the change number cannot tell: the Pi's records change it too
        try:
            library = L.MaskLibrary(M.LibraryFolder(self.Options.library))
            pi = M.OpenPi(ui, library, self.Options.pi)
            if pi.Start(ui) and pi.Lacks():
                M.SendToPi(ui, library, pi, False)
            M.Generate(ui, library, M.OpenFrame(library, self.Options.frame), pFiles, nFiles, name, pi, saved)
        except M.Cancelled:
            ui.Say("Stopped. No new mask was saved, and no ID was used.", "warn")
        except (M.Refused, L.LibraryError, mask_frame.FrameError) as e:
            ui.Say("%s\nNo new mask was saved." % e, "refuse")
        except Exception:
            ui.Say("The tool itself failed. %s Please report this text:\n%s" % (
                "The masks WERE saved in the library, with their IDs." if saved else "No new mask was saved.", traceback.format_exc()), "refuse")
        if saved and pi.Address:
            M.SendToPi(ui, library, pi)
        elif saved:
            ui.Say("These masks are not in the library on the Pi. The button Send to the Pi asks for the Pi's address.")
        self.Inbox.put(("done", os.path.dirname(library.Path(saved[0]["Step"])) if saved else "", library is not None))

    def WorkSend(self, folder):
        """The button Send to the Pi."""
        ui = WindowUi(self)
        try:
            library = L.MaskLibrary(M.LibraryFolder(self.Options.library))
            M.SendToPi(ui, library, M.OpenPi(ui, library, self.Options.pi))
        except (M.Refused, L.LibraryError) as e:
            ui.Say(str(e), "refuse")
        except Exception:                                            # a library on a network drive that is away, for example
            ui.Say("The sending failed. Please report this text:\n%s" % traceback.format_exc(), "refuse")
        self.Inbox.put(("done", folder, True))

    # ---- the window's side
    def Poll(self):
        try:
            while True:
                self.Handle(*self.Inbox.get_nowait())
        except queue.Empty:
            pass
        self.Root.after(50, self.Poll)

    def Handle(self, what, *a):
        if what not in ("say", "busy", "show"):
            self.Waiting = True
        if what == "say":
            self.Write(*a)
        elif what == "busy":
            self.Write(a[0], "note")
            self.Clear()
            bar = ttk.Progressbar(self.Asking, mode="indeterminate")
            bar.pack(fill="x")
            bar.start(15)
        elif what == "show":
            self.Scene = a[0]
            self.Paint()
        elif what == "ask":
            self.AskButtons(*a)
        elif what == "text":
            self.AskEntry(*a)
        elif what == "files":
            self.Question(a[0])
            self.Button("Choose files...", self.PickFiles, True)
            self.Button("Stop", lambda: self.Answer(None))
        elif what == "done":
            self.Clear()
            if a[0]:
                self.Button("Open the folder of the mask", lambda: self.OpenFolder(a[0]))
            if a[1]:
                self.Button("Send to the Pi", lambda: self.SendAgain(a[0]))
            self.Button("Another set", self.Again, True)
            self.Button("Close", self.Close)

    def Write(self, text, level="note"):
        self.Log.config(state="normal")
        self.Log.insert("end", {"warn": "WARNING: ", "refuse": "PROBLEM: "}.get(level, "") * (not text.startswith("WARNING")) + text
                        + "\n", level)
        self.Log.config(state="disabled")
        self.Log.see("end")

    def Clear(self):
        for w in self.Asking.winfo_children():
            w.destroy()

    def Question(self, text):
        self.Clear()
        label = ttk.Label(self.Asking, text=text, wraplength=560, justify="left", font=("Segoe UI", 10, "bold"),
                          foreground=Colors["ask"])
        label.pack(anchor="w", pady=(0, 6))
        self.Asked = text

    def Button(self, text, command, first=False):
        b = ttk.Button(self.Asking, text=text, command=command)
        b.pack(fill="x", pady=2)
        b.bind("<Return>", lambda e: command())
        if first:
            b.focus_set()

    def AskButtons(self, question, options):
        self.Question(question)
        for k, (value, label) in enumerate(options):
            self.Button(label, lambda v=value, l=label: self.Answer(v, l), k == 0)

    def AskEntry(self, question, default, problem):
        self.Question(question)
        if problem:
            ttk.Label(self.Asking, text=problem, wraplength=560, foreground=Colors["refuse"]).pack(anchor="w", pady=(0, 6))
        self.Entry = ttk.Entry(self.Asking, font=("Segoe UI", 11))
        self.Entry.insert(0, default)
        self.Entry.pack(fill="x", pady=4)
        self.Entry.focus_set()
        self.Entry.bind("<Return>", lambda e: self.SendEntry())
        self.Button("OK", self.SendEntry)
        self.Button("Stop", lambda: self.Answer(None))

    def SendEntry(self):
        text = self.Entry.get().strip()
        self.Answer(text, text)

    def PickFiles(self):
        names = filedialog.askopenfilenames(parent=self.Root, title=self.Asked, initialdir=self.Folder or None,
                                            filetypes=[("DXF drawings", "*.dxf"), ("All files", "*.*")])
        if names:
            self.Folder = os.path.dirname(names[0])
            self.Answer([os.path.normpath(n) for n in names], ", ".join(os.path.basename(n) for n in names))

    def Answer(self, value, shown="Stop"):
        self.Clear()
        self.Waiting = self.Warned = False
        self.Write("%s\n  > %s" % (self.Asked, shown), "ask")
        self.Answers.put(value)

    def Paint(self):
        if self.Scene:
            mask_picture.Paint(self.Canvas, self.Scene)
        else:
            self.Canvas.delete("all")

    def Again(self):
        self.Clear()
        self.Waiting = self.Warned = False
        self.Write("\n", "note")
        self.Start()

    def SendAgain(self, folder):
        self.Clear()
        self.Waiting = self.Warned = False
        self.Thread = threading.Thread(target=self.WorkSend, args=(folder,), daemon=True)
        self.Thread.start()

    def OpenFolder(self, path):
        if os.name == "nt":
            os.startfile(path)

    def Close(self):
        # while masks are being built or saved, only a second click closes the window
        if not self.Waiting and not self.Warned:
            self.Warned = True
            self.Write("Still working. Close again to stop anyway.", "warn")
            return
        self.Closed = True
        self.Answers.put(None)
        M.StopBuilds()
        pi_link.StopAll()
        self.Root.destroy()


def Run(options):
    window = Window(options)
    window.Root.mainloop()
    window.Thread.join(10)                                           # what is being written to the library gets finished
    return 0
