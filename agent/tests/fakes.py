"""Stand-ins for the voice and the model, so the flow can be driven without either."""

import asyncio

from documents import make_document
from flow import ConversationFlow
from reader import Reader

BILL = (
    "Bijli Vitran Nigam. Electricity bill for April. Amount due: Rs. 1,240. "
    "Pay by 15 May at any counter. Consumer number 884211."
)
SCAM = "Your account will be blocked today. Send your OTP 445566 now at http://bad.example/kyc"
MEDICINE = "Paracetamol Tablets IP 500 mg. Dosage: as directed by the physician. Mfg 01/2026 Exp 12/2027. Batch No A12."


class Speech:
    def __init__(self, source, record):
        self.source, self.record = source, record
        self.text = source if isinstance(source, str) else None
        self.interrupted, self._done, self._callbacks = False, False, []

    def done(self):
        return self._done

    def add_done_callback(self, callback):
        if self._done:
            callback(self)
        else:
            self._callbacks.append(callback)

    def interrupt(self, force=False):
        self.finish(interrupted=True)

    async def words(self):
        if self.text is None:
            self.text = "".join([piece async for piece in self.source]).strip()
        return self.text

    def finish(self, interrupted=False):
        if self._done:
            return
        self.interrupted, self._done = interrupted, True
        for callback in self._callbacks:
            callback(self)


class Model:
    """Answers each kind of document request with a set value; records what it was sent."""

    def __init__(self, **answers):
        self.answers = {"explain": "Bijli ka bill hai, 1240 rupaye.", "scam": '{"flags": []}', **answers}
        self.requests = []
        self.gate = None  # set to an Event to hold requests back

    async def __call__(self, system, user):
        self.requests.append((system, user))
        if self.gate is not None:
            await self.gate.wait()
        for start, kind in (
            ("Explain the document", "explain"),
            ("Answer the question", "answer"),
            ('Reply with JSON only: {"flags"', "scam"),
            ('Reply with JSON only: {"name"', "medicine"),
            ("Translate the text", "translate"),
        ):
            if system.startswith(start):
                value = self.answers.get(kind)
                if callable(value):
                    value = value(system, user)
                if value is None:
                    raise RuntimeError("model unavailable")
                return value
        raise AssertionError(system)


class Call:
    def __init__(self, language="hinglish", timeout_s=30.0, **answers):
        self.language = language
        self.said, self.pushed, self.paces, self.ended, self.idle = [], [], [], 0, 0
        self.model = Model(**answers)
        self.flow = ConversationFlow(
            Reader(self.model),
            say=self._say,
            language=lambda: self.language,
            push=lambda method, payload: self.pushed.append((method, payload)),
            end=self._end,
            change_language=self._change,
            set_pace=self.paces.append,
            resume_idle=self._idle,
            timeout_s=timeout_s,
        )

    def _say(self, source, record):
        self.said.append(Speech(source, record))
        return self.said[-1]

    def _change(self, code):
        self.language = code

    def _end(self):
        self.ended += 1

    def _idle(self):
        self.idle += 1

    def load(self, text=BILL, **options):
        self.flow.load(make_document(text), **options)

    async def settle(self):
        for _ in range(5):
            await asyncio.sleep(0)
        if self.flow._task is not None:
            await asyncio.wait([self.flow._task])
        await asyncio.sleep(0)

    async def last(self):
        return await self.said[-1].words()

    def pushes(self, method):
        return [payload for name, payload in self.pushed if name == method]
