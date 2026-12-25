"""The `zrb-nudge` command line's commands."""


class Refused(Exception):
    """A command that will not do its job, and the sentence that says why.

    A command returns what it has to say; this is the one thing it cannot say by
    returning. The console script prints the sentence on stderr and exits 1, and
    the zrb task fails with it, so both report a refusal the same way.
    """
