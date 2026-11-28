const EXAMPLES = [
  'Beti ka message padho',
  'Rahul ko reply bhejo',
  'Read the message from the bank',
  'Sharma store ko 240 rupaye bhejo',
  'Mere haath mein kitne rupaye ka note hai?',
]

export default function Help() {
  return (
    <>
      <h1 className="text-4xl font-bold">Help</h1>
      <h2 className="mt-6 text-3xl font-bold">What you can say</h2>
      <ul className="mt-2 list-disc pl-8">
        {EXAMPLES.map((e) => (
          <li key={e}>{e}</li>
        ))}
      </ul>
      <p className="mt-4">
        Before a reply is sent or a payment made, Drishti reads it back. Wait until she finishes, then say{' '}
        <strong>haan</strong> or <strong>yes</strong> to go ahead, or <strong>nahi</strong> or <strong>no</strong> to cancel.
      </p>
      <h2 className="mt-6 text-3xl font-bold">Practice payment</h2>
      <p className="mt-2">
        You can pay Sharma General Store or Gupta Medical Store, from 1 to 10,000 rupees. After your yes, the mic
        turns off and you type any made-up PIN. Never type your real UPI PIN. Escape or Cancel payment cancels it.
      </p>
      <h2 className="mt-6 text-3xl font-bold">Banknote check</h2>
      <p className="mt-2">
        Drishti says the camera is on. Hold one note flat, in good light, about a hand&apos;s length from the camera.
        One picture is taken after a few seconds, then the camera turns off. The picture is sent to an online service
        and is not saved by this app. It does not check whether a note is genuine.
      </p>
      <h2 className="mt-6 text-3xl font-bold">Demo mode</h2>
      <p className="mt-2">
        A scripted version with recorded voice that works without internet. It does not use the microphone or camera:
        you press a button for each thing you would say. It starts by itself if the live assistant cannot be reached,
        and you can choose it on the Home page.
      </p>
      <h2 className="mt-6 text-3xl font-bold">How to stop</h2>
      <p className="mt-2">
        Say only <strong>ruko</strong>, <strong>band karo</strong>, <strong>bas</strong>, <strong>stop</strong> or{' '}
        <strong>cancel</strong>. You can also press the Stop button or the Escape key.
      </p>
      <h2 className="mt-6 text-3xl font-bold">Please know</h2>
      <p className="mt-2">
        This is a demo. Messages are samples, nothing is really sent and no money moves. Your speech is sent to
        online services to understand and answer you.
      </p>
    </>
  )
}
