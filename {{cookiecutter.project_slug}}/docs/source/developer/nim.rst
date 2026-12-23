Installing nim
==============

The commands for the server are tasks in the file ``robot.nims``: the first
setup, deploys, backups, copying the database and media, and building this
documentation. They are run with `nim <https://nim-lang.org/>`_, so that one
short command replaces a row of ``ssh``, ``dokku``, ``scp`` and ``git`` commands:

.. code-block:: shell

   nim deploy robot.nims

nim is only needed on the computer you work on, not on the server. The website
itself does not use it, and it runs without it. You do not need to know the
nim language, and the tasks need no C compiler, even if an installer offers
or asks for one.

Windows
-------

.. code-block:: powershell

   winget install nim.nim

Or download the zip file from https://nim-lang.org/install_windows.html,
extract it, and run ``finish.exe`` in it, which adds nim to the ``PATH``.

macOS
-----

.. code-block:: shell

   brew install nim

Linux
-----

.. code-block:: shell

   curl https://nim-lang.org/choosenim/init.sh -sSf | sh

This is choosenim, the installer of the nim project. It also works on macOS.
At the end it shows a line that adds ``~/.nimble/bin`` to the ``PATH``; put it
into your shell's profile. The nim packages of Linux distributions are often
much older.

Check the installation
----------------------

Open a **new** terminal in the root folder of the project:

.. code-block:: shell

   nim --version
   nim help robot.nims

The second command lists all tasks. If ``nim`` is not found, its folder is not
in the ``PATH`` yet, or the terminal was open before the installation.

Other programs the tasks use
----------------------------

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Program
     - Needed for
   * - ``git``, ``ssh``, ``scp``
     - Everything on the server. Windows 10 and later have ``ssh`` and
       ``scp``.
   * - ``uv``
     - The documentation and local Django commands.
   * - ``docker``
     - The local database.
   * - ``rsync``
     - Copying media and uploading this documentation. Windows does not have
       it; install it, or run these tasks in WSL, with nim installed there.

For access to the server your ssh key must be registered there, see the
project's ``README.md``.

Without nim
-----------

Every task can be done by hand: open ``robot.nims``, find the task, and run
its commands one by one. ``run(...)`` is a command on the server, ``local(...)``
one on your computer. A deploy, for example, is a ``git push`` of the branch to
the server.
