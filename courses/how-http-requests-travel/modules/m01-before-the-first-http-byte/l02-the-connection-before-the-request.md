# The connection before the request

By the end of this lesson you will be able to:

- Identify the address and port a `curl -v` transcript names as the endpoint the connection was opened to
- Distinguish the TCP connection in a transcript from the HTTP request that travels over it
- Use `ss` to observe the socket a client holds to a remote address and port
- Describe the client-side evidence that a request failed while the connection was being opened

## Where the last session stopped

The last session ended with an address in hand and nothing done with it.

You ended *From a name to an address* (`m01-l01`) holding one address, picked out of the
records the resolver returned, each of them carrying a TTL. Nothing has been opened to that
address. Not a single byte has left your machine for it yet.

This session covers the step that closes that gap. It starts from the address you hold, ends
with an open connection to it, and stops there — before the first byte of an HTTP request
exists.

## How many connections did two requests open?

Here is a question worth committing to an answer on before you read on.

You run two `curl` requests to the same host, one immediately after the other. How many
connections did that open, and what caused each one to be opened?

Most people answer two, one per request, and name the sending of each request as the cause.
That is a reasonable reading of what you can see. The request is the thing you issue, the
thing that shows up in the output, and the thing that comes back with a result. Everything
else appears to happen because you asked for it.

Write your answer down before you carry on. A transcript later in this lesson settles it.

## What a connection is opened to

An address is somewhere to send bytes to. It is not yet a way to send them. Before a request
can travel anywhere, your client and the machine at that address have to agree that they are
talking, and reaching that agreement is a step of its own with a product of its own.

The product is a **TCP connection**. That is a two-way channel between a client and a server,
opened between an address and port at each end and completed before any data travels over it.
TCP is the Transmission Control Protocol, the thing HTTP/1.1 runs on top of.

Notice the phrase "an address and port". You typed neither. Three things are in play here and
the lesson depends on keeping them apart:

- The **hostname** is the name that was looked up.
- The **IP address** is what a connection is opened to.
- The **port** is a number that identifies which listener at an address a connection is
  opened to, so one machine can hold many of them at once.

One machine can run a web server, a mail server and a database behind the same address. The
port decides which of them your bytes reach.

So where did the port come from? Look at the URL again.

```text
https://example.com/
```

There is a scheme, a hostname and a path in there. There is no port. The port came from the
scheme: `https` means port 443, the way `http` means port 80. A common wrong answer is that
the URL supplied the port. It did not. It supplied a hostname, which had to be resolved, and
a scheme, which implied a number that appears nowhere in what you typed.

The diagram below traces both values a connection is opened to back to where each one came
from.

```mermaid
flowchart TD
  accTitle: Where the address and the port come from
  accDescr: The URL supplies a hostname that resolves to an IP address and a scheme that implies a port, and the connection is opened to both values together.
  URL["URL you typed"] --> Host["Hostname"]
  URL --> Scheme["Scheme https"]
  Host -->|resolves to| IP["IP address"]
  Scheme -->|implies| Port["Port 443"]
  IP --> Conn["Connection endpoint"]
  Port --> Conn
```

The connection to that endpoint is opened by a short exchange between the two machines that
carries no HTTP at all — the TCP handshake. It runs to completion first. Only afterwards does
a request exist as bytes on the wire.

**Key insight:** the connection is one thing, and the request is a different thing that
travels over it. One connection can carry several requests in sequence. The number of
connections a run opens is therefore not the number of requests it makes.

## Reading the connection off a transcript

Two claims from the last section are now checkable against real output: that a connection
names an address and a port, and that the connection count is not the request count.

Every transcript in this lesson comes from the same public endpoint the last session used,
`example.com`, reached with no root. The `--http1.1` flag keeps the exchange on the version
this course uses. The addresses shown are documentation addresses, so the ones you see will
differ.

### Reading the address and the port off a connection line

Run one ordinary request:

```bash
curl --http1.1 -v https://example.com/ > /dev/null
```

Two lines near the top of the output carry the whole of this example:

```text
*   Trying 192.0.2.10:443...
* Connected to example.com (192.0.2.10) port 443
```

1. **Find the single line where curl reports connecting.** It is the second one, the line
   beginning `Connected to`. There is one of them, and it appears before anything was sent.
2. **Read the address off that line.** It is `192.0.2.10`, in brackets after the hostname.
3. **Read the port off the same line.** It is `443`, at the end.
4. **Trace the address back.** It is not in your command. Your command carried
   `example.com`, and that hostname was resolved into this address before the line was
   printed.
5. **Trace the port back.** It is not in your command either. The `https` scheme supplied it.

Steps 2 and 3 take a few seconds. Steps 4 and 5 are a different act: the line reports two
values side by side, and says nothing about the fact that they arrived from two unrelated
places. Reading a connection line is not the same as knowing where it got its values.

### Two requests over one connection, and the same two over two

Now the count. Ask for two URLs on one host in a single invocation:

```bash
curl --http1.1 -v https://example.com/ https://example.com/index.html > /dev/null
```

```text
*   Trying 192.0.2.10:443...
* Connected to example.com (192.0.2.10) port 443
[lines removed]
> GET / HTTP/1.1
> Host: example.com
[lines removed]
* Re-using existing connection with host example.com
> GET /index.html HTTP/1.1
> Host: example.com
[lines removed]
* Connection #0 to host example.com left intact
```

One `Connected to` line. Two request lines. The evidence for the count is the line reporting
re-use: curl states there that it is sending the second request over the connection it
already has. The exact wording of that line has changed between curl releases, so match on
the report of re-use rather than on the sentence.

Now ask for the same two URLs, in the same order, on the same host — as two invocations:

```bash
curl --http1.1 -v https://example.com/ > /dev/null
curl --http1.1 -v https://example.com/index.html > /dev/null
```

```text
*   Trying 192.0.2.10:443...
* Connected to example.com (192.0.2.10) port 443
[lines removed]
> GET / HTTP/1.1
> Host: example.com
[lines removed]
* Closing connection

*   Trying 192.0.2.10:443...
* Connected to example.com (192.0.2.10) port 443
[lines removed]
> GET /index.html HTTP/1.1
> Host: example.com
[lines removed]
* Closing connection
```

Only one thing changed between the two runs: how the requests were issued. The host is the
same, the two URLs are the same, and their order is the same. The request count is two in
both runs. The connection count is one in the first and two in the second.

The second run opens a second connection because the second invocation is a separate process
with nothing to re-use. That is all the difference amounts to.

If a request were what opens a connection, the two counts could never come apart. Here they
have.

The sequence below generalises the first run: both requests travelled over a connection that
was already complete before either of them was written.

```mermaid
sequenceDiagram
  accTitle: Two requests over one connection
  accDescr: curl opens one TCP connection to the endpoint and then sends both requests over it in sequence, receiving a response to each.
  participant C as curl
  participant S as example.com port 443
  C->>S: opens connection
  S-->>C: connection ready
  C->>S: GET /
  S-->>C: response
  C->>S: GET /index.html
  S-->>C: response
```

## The connection seen from outside curl

Everything so far is curl's account of itself. If the connection is a real object rather than
a story curl tells, some other program ought to be able to see it. One can.

### Finding the row for a transfer you are running

1. **Start a slow transfer in one shell and leave it running.** The document at this endpoint
   is small, so hold it open with curl's own rate limit. Lower the number further if it
   finishes before you can switch shells.

   ```bash
   curl --http1.1 --limit-rate 100 -o /dev/null https://example.com/
   ```

2. **Run `ss` in a second shell, restricted to TCP connections.** `-t` restricts the output to
   TCP, and `-n` keeps addresses numeric instead of resolving them back to names. `ss` only
   reports; it changes nothing and needs no root.

   ```bash
   ss -tn
   ```

   ```text
   State   Recv-Q   Send-Q     Local Address:Port      Peer Address:Port
   ESTAB   0        0          192.168.1.24:41528      192.0.2.10:443
   ```

3. **Match a row's remote endpoint to the address and port curl reported.** The Peer column
   reads `192.0.2.10:443`, which is what the `Connected to` line named. That match is what
   makes this row yours, and it is the only thing that does. Position in the output means
   nothing.
4. **Read that row's local endpoint and its state.** The local endpoint is
   `192.168.1.24:41528` — your machine's address, and a port the kernel picked for this
   connection. The state is `ESTAB`, meaning the connection is open and usable. Other states
   exist for connections being set up or torn down.
5. **Note that no column of the row names a request.** There is no method here, no path, no
   status. The two queue columns are not this lesson's business.

That local endpoint has a name of its own. A **socket** is one end of a connection as the
operating system holds it, identified by the local address and port it occupies. curl does not
own it. The kernel does, which is why a different program in a different shell can list it.

And the row says nothing about a request, because the connection is not a request. It is the
channel a request would travel over, sitting there whether one is in flight or not.

## Find your own socket

Your turn. This is the same procedure against your own machine, and the point is to identify
the row by evidence rather than by luck.

Start a transfer you can keep open, then in a second shell run `ss -tn`.

```bash
curl --http1.1 --limit-rate 100 -o /dev/null https://example.com/
```

Write down four things about your row:

- its local endpoint
- its remote endpoint
- its state
- what told you the row was yours rather than another program's

**Watch out:** several rows can share one remote address. If a browser or another tool is
already talking to the same host, you will see more than one. The local port is what separates
them, and the surest check is that your row disappears when you stop the transfer.

If your network will not hold a transfer open long enough, finish from the capture below.
Working from it is a legitimate way to complete this task, as long as you say that is what
you did. The row for the transfer is not the first one.

```text
State   Recv-Q   Send-Q     Local Address:Port      Peer Address:Port
ESTAB   0        0          192.168.1.24:44962      198.51.100.7:443
ESTAB   0        0          192.168.1.24:39104      192.0.2.10:443
ESTAB   0        0          192.168.1.24:52310      198.51.100.7:443
```

## Mark the transcript and count

This is the section the lesson turns on. It asks you to commit to three answers before you
read any of them.

The transcript below covers two sequential requests to one host. The lines are numbered so you
can mark them.

```text
 1  *   Trying 192.0.2.10:443...
 2  * Connected to example.com (192.0.2.10) port 443
 3  [lines removed]
 4  > GET / HTTP/1.1
 5  > Host: example.com
 6  [response lines removed]
 7  * Re-using existing connection with host example.com
 8  > GET /index.html HTTP/1.1
 9  > Host: example.com
10  [response lines removed]
11  * Connection #0 to host example.com left intact
```

Do these three things, in this order, writing each answer down before you start the next:

1. Mark the line where the connection was established, and the line where each request began.
2. State how many connections were opened over the whole run.
3. Predict: had the run stopped between your first two marks, would the server have seen a
   request at all — and what in the transcript is your evidence either way?

The third answer only means something once the first two are on paper. Do not read on until
all three are.

The connection was established at line 2, and the requests began at lines 4 and 8. One
connection was opened. Had the run stopped between line 2 and line 4, no request would have
reached the server — and the evidence is an absence, not anything on screen. There is no sent
line above line 4. Nothing was written to that connection before it.

Two answers are worth naming as wrong. A count of two reads line 7 as a second connection,
when it is curl reporting that it did not open one. And treating line 4 as the thing that
opened the connection puts the request before line 2, which the transcript flatly contradicts.

## When the connection is what fails

A stage is easiest to recognise from what it looks like when it breaks. Both transcripts below
stop while the connection was being opened, from this command:

```bash
curl --http1.1 -v --connect-timeout 5 https://example.com:8080/ > /dev/null
```

Transcript A:

```text
*   Trying 192.0.2.10:8080...
* connect to 192.0.2.10 port 8080 failed: Connection refused
* Failed to connect to example.com port 8080 after 31 ms: Couldn't connect to server
* Closing connection
curl: (7) Failed to connect to example.com port 8080 after 31 ms: Couldn't connect to server
```

Transcript B:

```text
*   Trying 192.0.2.10:8080...
* Failed to connect to example.com port 8080 after 5002 ms: Timeout was reached
* Closing connection
curl: (28) Failed to connect to example.com port 8080 after 5002 ms: Timeout was reached
```

Answer three questions about each, and commit before reading on:

1. What has curl told you it was doing?
2. What would a successful run have shown that is absent here?
3. Did the far end give the same answer in both cases?

In both, curl names the address and the port it was trying: `192.0.2.10` and `8080`. In both,
what a successful run would have shown is missing — there is no `Connected to` line, no line
curl sent, and no line curl received. That absence is the signature of a failure at this
stage.

The third question is the one that matters, and the answer is no. A refusal is an answer. It
arrives at once, in tens of milliseconds, and it tells you something is reachable at that
address and nothing is listening at that port. A timeout is the absence of any answer: the
five seconds ran out with nothing coming back. The same address can produce either, depending
on what sits in front of it.

The tempting summary for both is "the server is down". It fits neither. In transcript A
something answered you. In transcript B nothing answered, which tells you nothing about the
server itself.

You now hold two failure signatures: the resolution failure from *From a name to an address*
(`m01-l01`), and this one. Two signatures are not enough to tell every kind of failure apart,
and you are not being asked to yet.

## Summary

A connection is opened to two values: an IP address, from resolving the hostname in your URL,
and a port, from the scheme. You wrote neither of them. A TCP connection is a separate thing
from the HTTP requests that travel over it. It is complete before the first request byte
exists, one connection can carry several requests in sequence, and the socket your kernel
holds for it names no request at all.

## Next: what runs over the connection

The connection is open, and bytes can now cross in both directions. Nothing so far has
established who is at the other end of it. Nothing so far conceals what you send over it
either: anything written to this connection as it stands would be legible to anyone on the
path. The next session is about the exchange that runs over this connection before any HTTP
does, and what it does and does not prove.
