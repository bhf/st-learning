# From a name to an address

By the end of this lesson you will be able to:

- Label each line of a `curl -v` transcript as curl's own commentary, a line curl sent, or a line curl received
- Explain why a `curl -v` transcript is one client's account of the exchange rather than the traffic that crossed the wire
- Use `dig` to obtain the address records a resolver returns for a hostname
- Explain why two clients resolving one hostname can legitimately reach different servers
- Identify the evidence in `curl -v` output that a hostname never resolved

## What sits between Enter and a response body

You type a command and press Enter. A moment later a response body scrolls past.

Between those two moments your machine did four things in order, and none of them announced itself. It turned the name in the URL into an address. It opened something to that address. The two ends agreed on how to protect what followed. Only then did the first byte of your request travel.

This course takes those four in order, one per session. This one is the first, and it stops there: a name becomes an address, and nothing has been sent.

That is a smaller subject than it sounds. It is also the cheapest place to go wrong, because every observation you make later is made through the output you are about to meet.

## The output you are about to trust

Add `-v` to a request and curl prints its working.

```bash
curl -sv --http1.1 https://example.com/ -o /dev/null
```

The `--http1.1` pins the exchange to the protocol version this course teaches, since a public endpoint will otherwise often pick a newer one.

A dozen lines come back. Some describe the server. Some look like what went out, and some look like what came in. If somebody asked you what crossed the network, this output is the only thing you have to point at.

Reading it as the traffic is a reasonable thing to do. It is laid out like a conversation, so it reads like one.

Hold that reading for a moment and count the lines. Then ask how many separate things had to happen for a body to come back at all. Is a dozen a plausible number for them?

The next section is where that reading falls.

## Whose account you are reading

A transcript is useful only when you know who wrote each line. Verbose curl output has three kinds of line, and the first character of a line decides which kind it is. Nothing else on the line takes part in that decision.

A line beginning `*` is curl talking about curl. It reports what curl is doing, what it has decided, or what state it holds. Nobody sent it and nobody received it. curl composed the sentence out of what it already knew.

A line beginning `>` is a line curl sent. A line beginning `<` is a line that came back. Those two are directions.

`*` is not a third direction, and this is the step people get wrong. Two of the prefixes mark traffic. One marks commentary.

**Learn the three as a set:** `*` is curl about itself, `>` is out, `<` is in. You will be asked to reproduce that with the output covered, so say it once out loud.

Now the half that carries more weight. Getting a body back from an HTTPS endpoint takes several distinct events, and most of them put nothing on screen at all.

A query went out to turn the name into an address, or curl would have had nothing to send to. A TCP handshake ran, or nothing could have travelled. A stream of TLS records then carried the request and the response. Name those three and leave them there — the second and third are later sessions' subjects, and this one does not explain them.

None of the three prints a line of its own. curl does print one `*` line saying a secure connection was established, and the prefix tells you what that line is. It is curl's summary of an outcome, not any of the records that produced it.

The diagram below sorts the events of a single request by what each one puts on screen.

```mermaid
flowchart TD
  accTitle: Which events in one request print a line
  accDescr: The name lookup, the TCP handshake and the TLS records each print nothing. Only the HTTP message sent and the HTTP message received print an arrow line, and curl's own state produces commentary lines that curl generates rather than receives.
  Lookup[Name lookup] --> Nothing[Prints nothing]
  Handshake[TCP handshake] --> Nothing
  Records[TLS records] --> Nothing
  Sent[HTTP message sent] --> Arrow[Prints an arrow line]
  Received[HTTP message received] --> Arrow
  State["curl's own state"] --> Star[Prints a commentary line]
```

So a transcript is evidence about the exchange rather than the exchange itself. It is one program's account of its own work, covering the parts it was built to mention. Every remaining session of this course leans on that distinction, so it is worth having in plain words now.

## Why one name has more than one answer

Two engineers look up the same hostname within a minute of each other. They get different addresses back. Which of them is looking at stale information?

Neither. The question has a false premise, and accepting it is the usual way to get this wrong. Picking a winner between two correct answers is not a smaller mistake than picking the wrong winner.

Here is what a lookup actually produces, in pieces worth keeping separate.

A **hostname** is the name in a URL that stands for a machine or service, such as the `example.com` in `https://example.com/`. It is a name, and you cannot send anything to a name.

**IP address** is short for Internet Protocol address. It is the numeric identifier of a machine on a network, such as `192.0.2.10`, and what a client actually sends to. Producing one is what the lookup is for.

A **resolver** is the service a machine asks to turn a hostname into records, chosen by the machine's configuration rather than by the hostname. Two machines sitting side by side can be configured to ask different ones.

A **record** is one entry in the answer a resolver returns, pairing a hostname with a single value such as an IP address and carrying a TTL. A **TTL**, short for time to live, is the number of seconds a record may be reused before a client has to ask a resolver for it again.

Read that back and notice what a lookup is not. It is not a value. It is a set of records, obtained from one particular resolver, each good for a stated number of seconds.

Once you hold that, the two engineers stop being a puzzle. There are three ordinary reasons their answers differ.

- They asked different resolvers, and different resolvers hold different answers.
- They asked from different locations, and the resolver answered each of them locally.
- One of them held a record whose TTL had run out, so it asked again and was given something new.

None of the three makes either engineer wrong. The sequence below shows the first one: a single hostname, two resolvers, two answers.

```mermaid
sequenceDiagram
  accTitle: One hostname, two resolvers, two answers
  accDescr: Client A asks its own configured resolver about a hostname and is given one address. Client B asks a public resolver about the same hostname at the same moment and is given a different address. Each client then reaches the server at the address it was given, and neither answer is wrong.
  participant A as Client A
  participant R1 as Own resolver
  participant S1 as Server 192.0.2.10
  participant B as Client B
  participant R2 as Public resolver
  participant S2 as Server 203.0.113.7
  A->>R1: asks about the hostname
  R1-->>A: 192.0.2.10
  A->>S1: reaches this address
  B->>R2: asks about the hostname
  R2-->>B: 203.0.113.7
  B->>S2: reaches this address
```

Each client picks an address out of the answer it was given and reaches it. Two people running one command, with no mistake between them, arrive in different places.

## Labelling a transcript line by line

Two sections back you were handed three prefixes and one claim about them: the lines are fewer than the events. Neither is an opinion to agree with. Both are procedures, and this is where you run them.

Below is the transcript from the command at the top of this lesson, cut to twelve lines and otherwise untouched. Every prefix is intact. One note before you read it: the addresses printed anywhere in this lesson come from the ranges reserved for documentation, so your own output will carry different numbers.

```text
*   Trying 192.0.2.10:443...
* Connected to example.com (192.0.2.10) port 443
* SSL connection using TLSv1.3
> GET / HTTP/1.1
> Host: example.com
> User-Agent: curl/<version>
> Accept: */*
>
< HTTP/1.1 200 OK
< Content-Type: text/html
< Content-Length: 1256
<
```

### Labelling every line of a successful transcript

Five passes, in order.

1. **Read only the first character of each line and group the lines by it.** Three groups come out: three `*` lines, five `>` lines, four `<` lines. You have not read a word of content yet, and the grouping is already finished.
2. **Assign the `*` lines to curl reporting its own state.** `Trying`, `Connected to` and the TLS line are curl describing where it had got to. Each one is a sentence curl wrote.
3. **Assign the `>` lines to the message curl sent.** That is the request line, three headers, and a bare `>` marking the blank line that ends them.
4. **Assign the `<` lines to the message that came back.** The status line, two headers, and the blank line again.
5. **Name one event in this request that printed no line at all.** The lookup is the easiest to spot. Line one already contains an address, and nothing above it says where that address came from.

Twelve lines. The first of them opens with an address curl had already obtained, and the work that produced it is nowhere in the output.

### The line that reads like the far end and is not

Take the second line on its own.

```text
* Connected to example.com (192.0.2.10) port 443
```

It names the server, its address and its port. It reads like the far end introducing itself, and it is the line people quote when asked what the server said.

Not a single byte of it crossed the network. curl composed the sentence out of state it already held, which is why it carries a prefix no received line carries.

Keep that boundary. Plausible content is no guide to where a line came from. The prefix is the guide, and the prefix is never ambiguous.

What that last number on the line is for is the next session's subject.

## What a `dig` answer actually says

`curl` shows you the address it used. It does not show you the answer that address was picked from, or what else was in that answer. To see it you ask a resolver yourself.

`dig` is the tool for that, and it is the only new command in this lesson.

### Reading a dig answer for one hostname

```bash
dig example.com A
```

Here is the answer, cut to the parts worth reading.

```text
;; QUESTION SECTION:
;example.com.          IN    A

;; ANSWER SECTION:
example.com.      300  IN    A    192.0.2.10
example.com.      300  IN    A    192.0.2.11

;; SERVER: <your-resolver-address>#53
```

Five steps, in order.

1. **Run `dig` against one public hostname.** The command above does it. The `A` asks for address records specifically.
2. **Find the line that echoes the name that was asked about.** Under `QUESTION SECTION` there is one, `;example.com.`, and it is the hostname you typed. The answer repeats the question so it cannot be mistaken for a reply to a different one.
3. **Find the answer lines and read the addresses off them.** Under `ANSWER SECTION` there are two lines, and the last field of each is an IP address: `192.0.2.10` and `192.0.2.11`.
4. **Count how many addresses came back.** Two. That count is the thing a dictionary has no room for.
5. **Read the lifetime sitting beside each record.** The `300` in each answer line is the TTL, in seconds. Five minutes from now, a client holding this has to ask again.

The `SERVER` line at the bottom names the resolver that answered. Keep an eye on it, because it is the whole of the next example.

### Two resolvers, two answers, one hostname

Not every hostname behaves this way. Many return the same answer wherever you ask from. The pair below was captured from one that does not.

Case one, the machine's own configured resolver:

```text
$ dig example.com A

;; ANSWER SECTION:
example.com.      300  IN    A    192.0.2.10

;; SERVER: <your-resolver-address>#53
```

Case two, a public resolver, asked at the same moment:

```text
$ dig @1.1.1.1 example.com A

;; ANSWER SECTION:
example.com.      300  IN    A    203.0.113.7

;; SERVER: 1.1.1.1#53
```

The hostname is identical. The moment is identical. The command differs by one argument, `@1.1.1.1`, which says which resolver to ask. The addresses differ.

One thing moved, and the answer moved with it. So a disagreement between two lookups is not evidence that either is stale or wrong.

The other two causes stay in prose for a reason. A contrast has to hold everything constant but one thing, and a single pair of captures can do that once. Location and an expired TTL would each need a pair of their own.

## Look up a name of your own

Now run it on a hostname you care about.

```bash
dig <hostname> A
```

Pick any public hostname you would reach with `curl`. Answer the same three questions the worked example asked, in your own output: which string is the name you asked about, which are the addresses that came back, and how many there are.

Then ask a different resolver the same thing and read its answer the same way.

```bash
dig @1.1.1.1 <hostname> A
```

One thing to expect. The two answers may well be identical, and for many hostnames they will be. That is not a failed exercise. Agreement proves nothing either way, because a resolver is allowed to give the same answer as another and often does. You are practising reading an answer, not manufacturing a difference.

If your network blocks queries to an outside resolver, the second command will time out. Working from the captured pair below is a legitimate way to finish, and the reading is the same.

```text
$ dig <hostname> A

;; ANSWER SECTION:
<hostname>.       60   IN    A    198.51.100.20

;; SERVER: <your-resolver-address>#53

$ dig @1.1.1.1 <hostname> A

;; ANSWER SECTION:
<hostname>.       60   IN    A    198.51.100.21
<hostname>.       60   IN    A    198.51.100.22

;; SERVER: 1.1.1.1#53
```

Two answers, three addresses between them, and a TTL of sixty seconds on every record. Neither answer is wrong.

## When the name never resolves

Everything so far has worked. Here is the same stage failing.

```text
$ curl -sv --http1.1 https://<hostname-that-does-not-exist>/
* Could not resolve host: <hostname-that-does-not-exist>
* Closing connection
curl: (6) Could not resolve host: <hostname-that-does-not-exist>
```

Three lines, and it stops. Answer two questions from it in writing.

First: which line tells you the name never became an address?

Second, and this is the one that matters: why is there no line after it?

The second question is what makes this signature recognisable rather than memorised. Work it out from what you now know a transcript contains, and from what curl would have needed in order to print a fourth line.

One answer to rule out. A reader meeting this for the first time tends to say the server is down. Check that against the transcript. Nothing here reports anything about a server, and no line claims to have reached one.

Keep the scope tight. This is what a resolution failure looks like, and that is all it is. Telling it apart from a failure at a later stage needs signatures you do not hold yet, and you meet those in the second module.

## What you now hold

A `curl -v` transcript is one client's account of what it did, in which only the `>` and `<` lines carry message content. A hostname resolves to a set of records from one resolver, each holding an IP address and each expiring when its TTL runs out.

## Next: an address, and nothing opened to it

You now hold an address, and you have sent nothing to it. The next session is about what has to exist before a single HTTP byte can travel. It starts from the second line of the transcript you labelled today — the one you were told not to trust for what it says about the far end.
