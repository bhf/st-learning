# What TLS proves and what it leaves visible

By the end of this lesson you will be able to:

- Use `openssl s_client` to retrieve the certificate a public HTTPS endpoint presents
- Distinguish what a validated certificate proves about the peer from what it leaves unproven
- Classify the parts of an HTTPS request as encrypted in transit or legible to an observer on the path
- Describe the client-side evidence that a request failed during the TLS handshake

## Where the last session stopped

You ended the last session with an open connection.

*The connection before the request* (`m01-l02`) took you from an address to a socket your
client holds. Bytes can cross it in both directions. Nothing about it establishes who is at
the other end, and nothing about it conceals what you send.

This session is about the exchange that runs over that open connection before any HTTP byte
does. It answers two questions. What does that exchange prove about the far end? And what
does it leave legible to anyone watching the network?

Then it stops. Reading the message itself is the next module.

## Two beliefs about one successful request

Before any of it is explained, two beliefs are worth putting on the table. Both are about a
single successful HTTPS request, and both are reasonable.

The first goes like this. You call a service you have never used before. The request
completes. No warning appears anywhere. So somebody has checked the organisation running
that server, and you can trust it with what you send.

The second goes like this. The request went over HTTPS, so it was encrypted end to end.
Anyone watching the network you are sitting on sees noise. They cannot tell which site you
reached, or what you asked it for.

Write down your own answer to each of these before you read on. What has a clean HTTPS
request told you about the organisation at the far end? And what can a watcher on the path
still work out about it?

These two are a pair on purpose. One overstates what the exchange proves. The other
overstates what it conceals. Both fail against the same single run — the one you are about
to make yourself — which is why it is worth holding them together.

For now, both stand.

## What the handshake actually settles

An open connection tells you that an address answered. It does not tell you whose machine
that is. The exchange in this section exists to narrow that gap, and it narrows it by
exactly one claim.

That exchange is a **handshake**: a short exchange that settles something between two
parties before the traffic it protects begins. The previous lesson used the word once, of
TCP, and deliberately left it undefined. Now it has a definition. From here on it means the
Transport Layer Security handshake — TLS — which runs over a connection that is already
open.

The claim gets built in three steps, and it is worth taking them in the order they actually
happen.

First, the server presents a **certificate**. That is a file naming a hostname and carrying
a signature from another party, which the server can only use if it holds the matching
private key.

Second, that signature comes from a **certificate authority**: the party whose signature on
a certificate vouches that the named hostname belongs to whoever holds the matching private
key.

Third, your client checks that signature against a set of authorities it was already
carrying. This is the step people picture wrongly. Your machine shipped with a list of
authorities it is willing to accept, and the check runs against that list. Nothing in the
handshake contacts the issuer. No approval is requested while your request is waiting. The
decision about whom to trust was made before you typed the command, and the handshake only
applies it.

The diagram below shows where that decision happens. Notice that the authority is not in
the exchange at all.

```mermaid
sequenceDiagram
  accTitle: Where the trust decision is made
  accDescr: The client opens a handshake, the server sends a certificate, and the client checks the signature and the name against authorities it was already carrying, contacting no third party.
  participant C as Client
  participant S as Server
  Note over C: Holds trusted authorities
  C->>S: opens handshake
  S->>C: sends certificate
  C->>C: checks signature
  C->>C: checks the name
  Note over C: Decision made locally
```

So the claim at the end of a completed handshake is narrow. This peer holds the private key
for a name an authority you already trusted vouched for. That is the whole of it.

Here is the other side of the line.

Who operates that machine is not in the claim. What they do with what you send them is not
in the claim. Whether the answer they return is correct, or safe, or even theirs, is not in
the claim.

**The catch:** the two sides differ in kind, not in strength. A certificate is not weak
evidence about the operator's conduct. It is no evidence about it. Vouching for a name is a
different act from vouching for whoever holds that name.

## What the encryption never covered

The handshake protects what comes after it. It cannot protect what came before it, and that
ordering decides the whole of this section.

Something had to carry the first packets to the right machine. That happened before there
were any keys to encrypt with, so it happened in the clear — and it stays in the clear.

The destination address is one of the addresses your resolver returned in *From a name to an
address* (`m01-l01`). Your client opened a connection to it, and every packet on the path
carries it. It has to. That is how the packet arrives.

The port sits beside it, legible, for the same reason.

Then there is the name. One address often hosts many sites, so the server needs to know
which certificate to present before it can present one. The client says so, and it says so
first. That is **SNI**: Server Name Indication, the hostname the client states in the clear
at the start of the handshake so the server knows which certificate to present. It is the
same hostname `m01-l01` looked up.

Inside the encryption is everything you wrote. The request line, with its path and its query
string. The headers. The body.

One more thing stays outside, and a learner who has only ever heard the word "encrypted"
rarely thinks of it: the size and timing of the exchange. How many bytes went each way, and
when. Encryption does not conceal that a large upload left your machine at 09:14.

The diagram below is one request with an outside and an inside.

```mermaid
flowchart LR
  accTitle: Outside and inside of one request
  accDescr: One HTTPS request splits into an outside carrying the address, port, SNI name, size and timing, and an inside carrying the request line, headers and body.
  R[One HTTPS request] --> O[Outside the encryption]
  R --> I[Inside the encryption]
  O --> A[Address and port]
  O --> N[Name in SNI]
  O --> T[Size and timing]
  I --> P[Path and query string]
  I --> H[Headers]
  I --> B[Body]
```

**Key insight:** the split is chronological, not a matter of strength. The parts that stay
legible stay legible because they had to travel before there was anything to encrypt with.

## Reading the certificate the endpoint presents

Theory can assert that two different parties appear in a certificate. Only the output can
show you where they are.

`openssl s_client` is the one new tool in this lesson, and it is the densest in the course.
It prints a long unbroken block: the certificate, then the negotiated parameters, then the
session state, with almost nothing to separate them. Both examples below come from one run
against the same public endpoint you have used since the first lesson.

### Retrieving a certificate and finding the two names in it

Run the tool against the endpoint in the form that terminates:

```bash
openssl s_client -connect <endpoint-host>:443 -servername <endpoint-host> </dev/null
```

The redirect at the end is the part to keep. Without it, your shell appears to hang. The
tool holds the connection open and waits for you to type something to send over it, which
looks identical to a broken command. Redirecting from `/dev/null` hands it an immediate end
of input, so it prints, exits, and gives your prompt back.

The output is long. Here is the part that matters, with the encoded certificate body and the
negotiated parameters cut out — they sit between these lines and the end of the output.

```text
CONNECTED(00000003)
---
Server certificate
subject=CN = <endpoint-host>
issuer=C = <country-code>, O = <authority-name>, CN = <authority-issuing-name>
---
```

Read it in this order:

1. `Server certificate` marks the block. It sits near the top, above everything about the
   session itself.
2. `subject=` carries the name that was vouched for. It is the hostname you asked for, and
   it is the name your client checked against the one it wanted.
3. `issuer=` carries the certificate authority that signed. The `O =` part is the
   organisation that runs it.
4. Read the two lines side by side before you go any further. They carry different names.
   One is the site; the other is the authority that vouched for the site.

That last step is the point of the example. The subject and the issuer are two parties, not
one. A server does not sign its own certificate into usefulness, and the output is where you
can see that it did not.

Your own output may lay out the fields slightly differently depending on the version of
`openssl` installed. The two labels, `subject=` and `issuer=`, are what you are looking for.

### The line in the output that reads like a verdict on the server

Near the end of that same output, one line looks like a conclusion:

```text
    Verify return code: 0 (ok)
```

Some builds also print a shorter `Verification: OK` higher up. Either way, it is the one
line in a wall of text that reads like an endorsement, and it is not one.

It reports the outcome of a check your client ran locally, against authorities it already
held, about one name. That is all it covers. It says nothing about who operates the machine,
and nothing about anything that machine returns to you.

This matters because of where you are standing. You have read the output, you can find the
two names in it, and the belief from the second section is still sitting there waiting to be
confirmed. So the natural move is to scroll for the line that agrees with it.

There isn't one further down. The corroboration is not lower in the output — it is absent
from the output entirely.

## Retrieve a certificate and split what it shows

Now do it yourself, against the same endpoint.

```bash
openssl s_client -connect <endpoint-host>:443 -servername <endpoint-host> </dev/null
```

Quote the two lines. Not a description of them — the lines themselves, copied out, one
carrying the subject and one carrying the issuer. Reporting a single name for both is the
common miss, and quoting is what catches it.

If your network blocks outbound connections to that endpoint, work from the excerpt printed
in the previous section and say that is what you did. Finishing from a capture is a
legitimate way to complete this.

Now the half that matters. From your own output, write two short lists.

- **What this run supports.** What do you now know about the peer, stated as narrowly as you
  can make it?
- **What this run leaves open.** What did you want it to tell you that it did not?

Commit both lists to paper before you read the next paragraph.

Here is the split. Supported: this peer holds the private key for a name a certificate
authority your machine already trusted vouched for, and your client verified that signature
and that name. Left open: who operates the machine, what they do with what you send, and
whether the response is correct or safe.

That settles the colleague who says the request went through over HTTPS with no warning, so
the service is safe to send customer records to. That conclusion is not weakly supported by
your run. It is not supported by it. Your output speaks about a key and a name, and their
claim is about an organisation's conduct.

## Sort one request into visible and encrypted

Take this request as given. It carries a hostname, a path, a query string, several headers
and a body.

```bash
curl --http1.1 -v \
  -H 'Accept: application/json' \
  -H 'X-Request-Source: checkout' \
  --data '<order-payload>' \
  'https://<endpoint-host>/orders/new?ref=summer&page=2'
```

Go through it once and place every part on one side or the other. Someone is watching the
network between you and that endpoint. Can they read this part, or not?

1. The path, `/orders/new`
2. The query string, `ref=summer&page=2`
3. The `Accept` header
4. The `X-Request-Source` header
5. The body

Place all five before you continue. Apply the rule you were given earlier: what had to
travel before there was anything to encrypt with stays legible.

Now two more, separately, and these are the ones the belief resists.

6. The destination address and port your client connected to
7. The hostname your client sent in SNI

Answers. Items 1 to 5 are inside the encryption — the request line with its path and query
string, both headers, and the body. Items 6 and 7 are outside it, readable by anyone on the
path. The address had to be readable for the packets to arrive. The name in SNI had to be
readable for the server to know which certificate to present.

If you also wrote down the size of the exchange and when it happened, give yourself the
credit. Nothing in the list prompted for it, and naming it means you applied the rule rather
than memorising the list.

## A run that stopped in the handshake

One last thing to recognise: what this stage looks like when it breaks.

Here is a run that stopped. The command was an ordinary request:

```bash
curl --http1.1 -v 'https://<endpoint-host>/'
```

```text
*   Trying <server-address>:443...
* Connected to <endpoint-host> (<server-address>) port 443
* TLS handshake, Client hello (1):
* TLS alert, handshake failure (552):
* Closing connection
curl: (35) <error text from your TLS library>
```

Your own output will carry a protocol version at the front of the two handshake lines and a
longer error string on the last one. The exact wording varies with the build of curl and the
TLS library under it.

Two questions.

**First,** in your own words, what has curl told you about the failure? Write one sentence.

**Second,** and this is the one that matters: what does this transcript already establish
about what happened before it stopped?

Answer the second before reading on.

The transcript shows a handshake that started. A handshake runs over an open connection, so
the connection to that address and port had already been made. And a connection needs an
address, so the hostname had already resolved. Both earlier stages completed. The failure is
evidence of their success.

The wrong reading here is that the host is unreachable. It is the reading that *The
connection before the request* (`m01-l02`) taught you to expect from a refusal or a timeout,
and this transcript rules it out. The machine answered, took the connection, and then the
two ends failed to agree during the handshake.

That is what this stage's failure looks like. You are not yet being asked to tell it apart
from a failure at another stage. That comes later in the course, with the full set of
signatures in front of you.

## Summary

A completed handshake supports one claim: the peer holds the private key for a name a
certificate authority your client already trusted vouched for. It says nothing about who
operates that machine, or whether its answers are sound.

The encryption covers the request line, the headers and the body. The destination address
and port, the hostname in SNI, and the size and timing of the exchange stay legible to
anyone on the path.

## Next: the message itself

Three stages are now behind you. A name became an address, a connection was opened to it,
and a handshake settled what could be settled about the far end. The channel is protected.
And not one byte of the message this course is named after has been read yet. Those `>` and
`<` blocks have been on your screen since the first lesson, scrolling past unexamined. The
next session reads them.
