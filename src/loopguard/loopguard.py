"""LoopGuard: fail-closed loop breaker for agent hands."""
class LoopStop(Exception): pass
class LoopGuard:
    def __init__(self, max_calls=150, identical_limit=2, idle_limit=3, fail_limit=5):
        self.max_calls=max_calls; self.identical_limit=identical_limit
        self.idle_limit=idle_limit; self.fail_limit=fail_limit
        self.calls=0; self._last=None; self._same=0; self._idle=0; self._fails=0; self.tripped=False
    def record(self, tool, args_repr, result_repr, ok=True, idle=False):
        if self.tripped: raise LoopStop("loopguard tripped; new human-started session required")
        self.calls+=1
        key=(tool,args_repr,result_repr)
        self._same=self._same+1 if key==self._last else 1
        self._last=key
        self._idle=self._idle+1 if idle else 0
        self._fails=0 if ok else self._fails+1
        if self.calls>self.max_calls or self._same>=self.identical_limit or self._idle>=self.idle_limit or self._fails>self.fail_limit:
            self.tripped=True; raise LoopStop(f"loopguard stop calls={self.calls} same={self._same} idle={self._idle} fails={self._fails}")
        return True
