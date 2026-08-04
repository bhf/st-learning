# Reading the exchange end to end

By the end of this lesson you will be able to:

- Explain how an HTTP message tells the receiver where each of its parts ends
- Classify each header in a transcript as the client asserting something about itself or the server describing the response it returned
- Interpret a status code as a claim the server is making about the request
- Trace a request end to end from a `curl -v` transcript, naming what each of the four stages contributed
- Attribute a failed request to resolution, connection, TLS, or the HTTP exchange using client-side evidence alone

## Three stages behind you, and the message unread

Three stages are behind you now. A name became an address, a connection opened to that
address, and a handshake settled what the far end could prove.

*What TLS proves and what it leaves visible* (`m01-l03`) closed on exactly that: the channel
is protected, and not one byte of the message has been read. The `>` and `<` blocks have
been on your screen since the first sitting. You have sorted them by direction and never
read them.

This sitting does two things. It reads the message those three stages carried. Then it reads
one whole run from the top as a single trace, which is what the course was for.

No new tool appears in this lesson. Everything here is `curl -v` and material supplied on the
page. That is true of no other lesson in the course, and it is what makes a final sitting
this ambitious affordable.

## What did curl have to know to print those lines?

Start with the blocks themselves, because they are stranger than they look.

```text
> GET /readings/north-quay HTTP/1.1
> Host: <endpoint-host>
> User-Agent: curl/<version>
> Accept: */*
>
```

In *From a name to an address* (`m01-l01`) you learned that `>` is what curl sent and `<` is
what came back. That was enough to sort lines by direction, and sorting was all you needed
then.

Here those two characters have to carry more weight.

Nothing on a network hands a program a line. What arrived was a stream of bytes with no
structure the connection knows anything about. Every line break above is curl's own reading
of that stream, printed back to you with a prefix bolted on the front. The blocks are not a
picture of the traffic. They are curl's parse of a message, which is a different object.

That is worth stopping on, because it turns the transcript from a printout into evidence.
curl could only print those lines because it had already found where each one started and
stopped. Something in the bytes told it.

So the question this lesson opens with is this. What did curl have to know about that stream
in order to break it into lines at all?

Answer that and you have the reason there is something in those blocks to read.

## A message that says where each of its parts ends

A receiver gets one pass at a stream. Bytes arrive, and it cannot scroll back or peek ahead
to see how far the message runs. So an HTTP message is built to be read forwards, and every
part of it announces its own end.

The shape is fixed. First one line, then a block of lines, then an empty line, then the body.

The first line is the **start line**. That is the first line of an HTTP message, carrying the
method and path in a request, and the protocol version, status code and reason phrase in a
response. Both directions have one.

When it is a response's, it has its own name: the **status line**. That is the start line of
a response, the one line that states the protocol version, the status code, and the reason
phrase that follows it. You now have one word for the position and one for the response's
instance of it.

Under it come the header fields. A **header field** is one line of the block after the start
line, written as a name, a colon and a value, carrying one assertion by whoever sent it. One
per line, in any order.

Your outcome for this section merges two ideas: where the parts sit, and what told the
receiver the body had ended. They were merged to fit a 30-minute sitting, not because they
are one idea. Take them apart.

**Half one is position.** The start line ends at its line break. The header block ends at an
empty line — a line with nothing on it. Not at the first line that looks like content, not at
a blank-ish line, and not at the point where the text stops resembling headers. The sender
sends an empty line on purpose, and that empty line is the mark. Miss it and every byte after
it is misread.

**Half two is delimitation**, and it is the harder one. The empty line says the body is
starting. Nothing about the body says it is finishing, because a stream has no end you can
see arriving. So the sender has to tell the receiver in advance, and it has two ways.

The first is **Content-Length**. It is a header field stating how many bytes of body follow
the header block, which the sender could only write if it counted before sending. The
receiver reads that many bytes and stops. No searching, no guessing.

The second is **chunked encoding**. It is a way of ending a body the sender could not measure
in advance, in which each piece announces its size and a zero-length chunk ends it. The sender
never commits to a total. It commits to one piece at a time, and the piece of size zero means
there are no more.

**Key insight:** the choice between the two records what the sender knew when it began
writing, not how big the body turned out to be. A sender reading a file it already has can
count first. A sender assembling a reply as it queries something else cannot, and chunked
encoding is what lets it start sending anyway.

Here is the whole rule as one picture. The boundaries fall in a fixed order, and only the
last one has two possible forms. A receiver reading in one pass always knows what it is
looking for next.

```mermaid
flowchart TD
  accTitle: Where each part of a message ends
  accDescr: A receiver reads the start line to its line break, then header fields to an empty line, then the body, which ends either at the byte count Content-Length stated or at a zero-length chunk.
  A[Start line] -->|ends at line break| B[Header fields]
  B -->|ends at empty line| C[Body]
  C -->|Content-Length| D[Ends at stated count]
  C -->|chunked encoding| E[Ends at zero-length chunk]
```

One honest note before you look at real output. HTTP/2 and HTTP/3 carry the same parts with
the same meanings — a start line's information, header fields, a body. They carry them as
binary frames rather than as delimited text. The frames announce their own lengths, so the
question is the same and the answer is different. The delimiters above are HTTP/1.1's answer
to a question every version has to answer. This matters to you practically: a modern public
endpoint will often negotiate HTTP/2, and your transcript will not look like the ones here.
Add `--http1.1` to every `curl` command in this lesson and you will see what is printed here.

## Headers and status lines are claims, not labels

A header field is not a label stuck on the message. It is somebody asserting something, and
the sender decides what to assert. Read one as a claim and you can ask whether it is true,
who made it, and what follows from it. Read it as a name and you can only recognise it.

Sorting them is the first move, and the prefixes already did most of the work. Every header
field in the `>` block is the client asserting something about itself or about what it will
accept. Every header field in the `<` block is the server describing the response it is
returning. Two groups, decided by who sent the line.

Three worked, by name:

- `Host` names which site at that address the request is for.
- `Accept` states what the client is willing to receive.
- `Content-Type` states how the returned bytes are to be read.

`Host` is where this module repays the first one. Its value is the same `hostname` the
`resolver` was given. It is also the same hostname the client had already stated once in
`SNI`, before any encryption began. A server holding many names needs it to know which
certificate to present.

Sit with that for a moment. This is the one place in the course where a single name appears
on both sides of the line `m01-l03` drew. In `SNI` it is legible to anyone on the path. In
`Host` it is inside the encryption, unreadable from outside. Same name, twice, for two
different readers — and the second is needed because an address alone never tells a server
which site was asked for.

Now the status line. You could already read a code out of output before this course started,
so that is not what is being added. What is being added is what a code asserts.

A status line makes two claims at once: something about the request the server received, and
something about what the client should do next. Three shapes cover most of what you will
meet:

- The thing you asked for is addressed elsewhere, and the request should be reissued at the
  location given.
- There is nothing at the path you asked for, and nothing further is being asked of you.
- The server is presently unable to serve the request, and a later attempt may succeed.

**Watch out:** naming the code is not answering the question. "It is a not-found" restates
what you knew before the course began. "The server has nothing at that path and is asking
nothing further of me" is the reading this outcome wants.

## Finding the ends in real responses

Theory can assert that a header block ends at an empty line. Only a printed response can show
you which characters on screen that is. Both examples come from the same public endpoint the
whole course has used. Where a block is curl's own output it is printed whole, with every
prefix intact, because you are about to point at marks in it.

### Marking the three ends in one response

This is the response to `curl -v --http1.1 https://<endpoint-host>/readings/north-quay`,
exactly as curl printed it:

```text
< HTTP/1.1 200 OK
< Date: Mon, 03 Aug 2026 09:14:22 GMT
< Content-Type: application/json
< Content-Length: 56
<
{"station":"north-quay","reading":11.4,"unit":"celsius"}
```

Five steps, in order.

1. **Find the status line and mark the break that ends it.** It is the first `<` line:
   `HTTP/1.1 200 OK`. The mark is the line break after `OK`, and nothing else about that line
   matters yet.
2. **Read down the header fields to the first empty line.** `Date`, then `Content-Type`, then
   `Content-Length`. Three lines, each a name, a colon and a value.
3. **Mark that empty line as the end of the header block.** It is the fifth line — the one
   carrying `<` and nothing after it. This is the step people get wrong. They mark the end of
   the headers at the JSON, because the JSON is where the content visibly starts. The JSON is
   one line too late. The empty line is the boundary, and it is there whether or not the body
   below happens to look like content.
4. **Find the header field that says how the body ends.** `Content-Length: 56`. The server
   knew the size before it started.
5. **Read the body against what that field said, and mark its end.** Count 56 bytes from the
   first `{`. The count runs out at the closing `}`, and that is the end of the body. Not
   where the output stops, not where the screen ends — where the count runs out.

Three marks, three different things read to place them. That is the whole of half one and
half two on one response.

### One body the sender measured, one it did not

Same endpoint, same kind of content: a station reading in JSON. What differs is what the
sender knew when it began writing.

The first case you have already seen. It stated the body's length in its header block:

```text
< HTTP/1.1 200 OK
< Content-Type: application/json
< Content-Length: 56
<
{"station":"north-quay","reading":11.4,"unit":"celsius"}
```

The second case is a request for the same station's recent readings, which the server
assembles as it goes. It cannot count what it has not built yet. Here is that response as a
capture of the bytes that arrived on the connection:

```text
HTTP/1.1 200 OK
Content-Type: application/json
Transfer-Encoding: chunked

2e
{"station":"north-quay","readings":[11.4,11.6,
1c
11.9,12.1],"unit":"celsius"}
0

```

That block is a capture, not curl output, and the difference is the point of the whole
lesson so far. curl reassembles a chunked body before it prints anything. Your own `curl -v`
would show a `< Transfer-Encoding: chunked` header field and then a body with no framing
visible. The framing is real. It reaches curl, curl consumes it, and it never reaches your
screen. Do not expect to reproduce this capture from your own terminal.

Read the two against each other. The first sender wrote `Content-Length: 56` because it had
the whole body in hand. The second sent `2e` — 46 bytes — then those 46 bytes, then `1c` for
28 more, then a `0` that announces a piece of no length and ends the body.

Both bodies have an unambiguous end. Neither receiver had to guess. What separates them is
not size, not content type and not the endpoint. It is whether the sender could count before
it started.

## One run, read from the top

Everything so far has been one stage of a request at a time, across four sittings. This is
where the four are read as one thing.

Below is a complete verbose transcript of a successful request. It is printed whole, and it
is the only whole trace in the course — every earlier lesson showed excerpts so that this one
could show all of it. The addresses in it are reserved for documentation, so yours will
differ.

```bash
curl -v --http1.1 https://<endpoint-host>/readings/north-quay
```

```text
* Host <endpoint-host>:443 was resolved.
* IPv6: (none)
* IPv4: 203.0.113.10, 203.0.113.24
*   Trying 203.0.113.10:443...
* Connected to <endpoint-host> (203.0.113.10) port 443
* ALPN: curl offers http/1.1
* TLSv1.3 (OUT), TLS handshake, Client hello (1):
* TLSv1.3 (IN), TLS handshake, Server hello (2):
* TLSv1.3 (IN), TLS handshake, Certificate (11):
* TLSv1.3 (OUT), TLS handshake, Finished (20):
* SSL connection using TLSv1.3 / <cipher-suite>
* ALPN: server accepted http/1.1
* Server certificate:
*  subject: CN=<endpoint-host>
*  issuer: CN=<authority-name>
* SSL certificate verify ok.
* using HTTP/1.1
> GET /readings/north-quay HTTP/1.1
> Host: <endpoint-host>
> User-Agent: curl/<version>
> Accept: */*
>
< HTTP/1.1 200 OK
< Date: Mon, 03 Aug 2026 09:14:22 GMT
< Content-Type: application/json
< Content-Length: 56
<
{"station":"north-quay","reading":11.4,"unit":"celsius"}
* Connection #0 to host <endpoint-host> left intact
```

### Tracing one successful run from the top

You are not recalling four stages in the order the course taught them. You are reading them
off a screen. A stage boundary is visible as a change in what the lines are *about*, and that
is the only thing you need to find them.

The first two stretches are worked below. The last two are yours.

1. **Mark where the name was resolved and read the address off.** The first four lines are
   about a name and the addresses it maps to. `Host <endpoint-host>:443 was resolved.` names
   the `hostname`. The `IPv4:` line carries two addresses, which is the `resolver`'s answer as
   a set of `record` entries, exactly as *From a name to an address* (`m01-l01`) described it.
   The `Trying` line shows the client taking one `IP address` out of that set: `203.0.113.10`.
2. **Name what resolution handed the connection.** One `IP address`. Nothing else in the
   transcript below that point could have happened without it, because there is no way to
   open anything to a name.
3. **Mark the connection line and read its address and port.** `Connected to <endpoint-host>
   (203.0.113.10) port 443` is one line and one whole stage. The address came from the
   resolution above it; the `port` came from the scheme, as *The connection before the
   request* (`m01-l02`) showed. This is the `TCP connection` whose `socket` you found with
   `ss` a module ago.
4. **Name what the connection handed the handshake.** An open path to the peer — a byte
   channel to that address and that port, over which something else can now run. The
   `handshake` lines that follow are the first thing to use it.
5. **Mark where the handshake's lines stop and the sent block begins.** The handshake stretch
   runs from `ALPN: curl offers http/1.1` down to `SSL certificate verify ok.` There the peer
   presented a `certificate` signed by a `certificate authority` the client was already
   carrying. Its last line is `using HTTP/1.1`. The next line begins with `>`, and the lines
   stop being about the channel and start being the message. That change of subject is the
   boundary.

**Now finish it.** Write down two things, in your own words, before reading on anywhere else:

- What the handshake stretch produced that the exchange could not have started without.
- What the exchange stretch produced for you, the caller who typed the command.

Then label the two unlabelled arrows in the diagram below. It shows each stage handing the
next one something it could not have begun without. That is also why the point a run stopped
at tells you which stages must have completed. Two of the four hand-offs are worked above.
The other two are the ones you wrote down a moment ago.

```mermaid
flowchart LR
  accTitle: What each stage hands the next
  accDescr: Resolution hands the TCP connection an IP address, the connection hands the handshake a path to the peer, and the last two hand-offs, from the handshake to the HTTP exchange and from the exchange to the caller, are left unlabelled for the reader to name.
  R[Resolution] -->|IP address| C[TCP connection]
  C -->|path to the peer| H[Handshake]
  H --> X[HTTP exchange]
  X --> Z[Caller]
```

One fact to carry forward, and do not do anything with it yet. A status line arriving at all
means the three stages before it completed. The next section is where that earns its keep.

## Your turn: mark, sort, and say what is being claimed

Three short productions on the transcript above, in this order. Each one feeds the next, so
work them in sequence and commit to all three answers in writing before you read the answers
underneath.

**One.** In the response block of that transcript, mark the end of the header block and the
end of the body. For each mark, write what you read to place it. This is the only point in
the lesson where you do the marking rather than watch it done.

**Two.** Sort every header field in the `>` and `<` blocks into two groups: the client
asserting something about itself, and the server describing the response it is returning.
Then pick any three and write what their sender is asserting by including them at all.

**Three.** Three status lines from the same endpoint on other days:

```text
< HTTP/1.1 301 Moved Permanently
< Location: /readings/north-quay/
```

```text
< HTTP/1.1 404 Not Found
```

```text
< HTTP/1.1 503 Service Unavailable
< Retry-After: 120
```

For each: what is the server claiming about the request it received, and what is it asking of
the client next?

**Watch out:** the answer to fail on the third is giving the code's usual name back. "It is a
not-found" is not an interpretation. It is the thing you could already do before this course
started, and the outcome exists to take you past it.

Committed? Then check.

**One.** The header block ends at the `<` line with nothing after it, read off the emptiness
of the line and nothing else. The body ends 56 bytes after the first `{`, read off
`Content-Length: 56`.

**Two.** Client side: `Host`, `User-Agent`, `Accept`. Server side: `Date`, `Content-Type`,
`Content-Length`. `Host` names which site at that address the request is for. `Accept` states
what the client is willing to receive. `Content-Type` states how the returned bytes are to be
read.

**Three.** The first says the thing you asked for is addressed elsewhere, and asks you to
reissue the request at the location it gives. The second says there is nothing at the path
you asked for, and asks nothing further of you. The third says the server is presently unable
to serve the request, and that a later attempt may succeed — with a hint at how long to wait.

## Two runs that went wrong

Here is the last thing the course has to give you, and it is the reason the three earlier
sittings were shaped the way they were.

Each of those lessons closed on one stage's failure signature, and none of them ever asked
you to tell one from another. That was deliberate. This is the first time in the course the
four are held against each other, and holding them against each other is what joins them.

Two runs below. Neither returned what was wanted, and they are different in kind, not merely
in stage. For each one, write three things, in this order:

1. The stage that produced the outcome.
2. The specific line you read that off.
3. What the transcript rules out.

The third is the one that turns recognition into attribution, and it is the one both the
checkpoint and the final assessment demand. Commit to all six answers before reading on.

**Run one.**

```text
* Host <endpoint-host>:443 was resolved.
* IPv4: 203.0.113.10
*   Trying 203.0.113.10:443...
* Connected to <endpoint-host> (203.0.113.10) port 443
* ALPN: curl offers http/1.1
* TLSv1.3 (OUT), TLS handshake, Client hello (1):
* TLSv1.3 (IN), TLS handshake, Server hello (2):
* TLSv1.3 (IN), TLS handshake, Certificate (11):
* SSL certificate problem: unable to get local issuer certificate
* Closing connection
curl: (60) SSL certificate problem: unable to get local issuer certificate
```

**Run two.**

```text
* Host <endpoint-host>:443 was resolved.
* IPv4: 203.0.113.10
*   Trying 203.0.113.10:443...
* Connected to <endpoint-host> (203.0.113.10) port 443
* SSL connection using TLSv1.3 / <cipher-suite>
* Server certificate:
*  subject: CN=<endpoint-host>
*  issuer: CN=<authority-name>
* SSL certificate verify ok.
* using HTTP/1.1
> GET /readings/north-quay HTTP/1.1
> Host: <endpoint-host>
> User-Agent: curl/<version>
> Accept: */*
>
< HTTP/1.1 503 Service Unavailable
< Date: Mon, 03 Aug 2026 09:31:07 GMT
< Content-Type: text/plain
< Content-Length: 24
< Retry-After: 120
<
Service temporarily down
```

Both answers are below. Do not read them until you have written six things down.

**Run one.** The stage is TLS. The line is `SSL certificate problem: unable to get local
issuer certificate`. curl checked the `certificate` it was presented and could not tie it to
an authority it was carrying.

This is the harder of the two, because of what rules out the other stages. Nothing in that
transcript says resolution worked. Nothing says the connection worked either. The evidence is
an *absence*: there is no complaint about a name, and no complaint about reaching an address.
A handshake cannot start without an open connection, and a connection cannot open without an
address, so both must have completed for these lines to exist at all. The transcript rules
out resolution and connection by never mentioning them.

That is worth naming as a habit. In a transcript, a stage that says nothing has usually
succeeded, because a stage that fails is the last thing curl prints.

**Run two.** The stage is the HTTP exchange, and the line is the status line
`HTTP/1.1 503 Service Unavailable`.

The code did not identify the stage. Its arrival did. A status line exists only if a message
was framed, sent and parsed. So resolution, the connection and the handshake all completed,
and the transcript rules all three out as the source of the problem. The reading to avoid is
"the server is down". That names a cause the transcript does not support, and it skips the
one thing the transcript does establish, which is that everything up to the exchange worked.

## What you now hold

A message tells its receiver where each of its parts ends. The start line ends at a line
break, and the header block ends at an empty line. The body ends where a `Content-Length`
said it would, or where chunked encoding's zero-length chunk says it does.

The four stages hand each other things, and that is what makes a failure attributable. A run
stops somewhere. Where it stopped names both what failed and what did not.
