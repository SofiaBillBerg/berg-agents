
"
"
"
T
h
e

o
n
e

p
r
o
c
e
s
s
-
w
i
d
e

r
e
g
i
s
t
r
y
,

a
n
d

t
h
e

o
n
e

p
l
a
c
e

i
t

i
s

b
u
i
l
t
.

T
w
o

m
o
d
u
l
e
s

u
s
e
d

t
o

b
u
i
l
d

t
h
e
i
r

o
w
n

`
`
H
a
r
n
e
s
s
(
)
`
`

i
n
s
t
a
n
c
e
s

a
n
d

c
a
c
h
e

i
t

u
n
d
e
r

t
h
e
i
r

o
w
n

n
a
m
e
:

t
h
e

c
h
a
t

r
o
u
t
e
s

c
a
c
h
e
d

o
n
e
,

t
h
e

a
g
e
n
t
-
r
u
n

t
o
o
l
s

c
a
c
h
e
d

a
n
o
t
h
e
r
.

O
n
e

a
p
p

t
h
e
r
e
f
o
r
e

h
e
l
d

t
w
o

a
g
e
n
t

l
i
s
t
s
,

s
o

a

p
l
u
g
i
n

t
o
g
g
l
e
d

i
n

o
n
e

p
l
a
c
e

l
o
o
k
e
d

u
n
c
h
a
n
g
e
d

i
n

t
h
e

o
t
h
e
r

-

t
w
o

r
o
s
t
e
r
s

d
i
s
a
g
r
e
e
i
n
g

a
b
o
u
t

w
h
a
t

a
g
e
n
t
s

e
x
i
s
t
.

T
h
i
s

i
s

t
h
a
t

s
i
n
g
l
e

c
a
c
h
e
.

I
n
f
e
r
e
n
c
e
-
f
r
e
e
,

b
e
c
a
u
s
e

a

r
e
g
i
s
t
r
y

h
e
r
e

e
x
i
s
t
s

t
o

A
D
D
R
E
S
S

a
g
e
n
t
s

(
b
u
i
l
d

o
n
e
,

r
e
a
d

i
t
s

c
a
t
a
l
o
g

e
n
t
r
y
)
,

n
e
v
e
r

t
o

r
u
n

a

m
o
d
e
l

i
t
s
e
l
f
:

a

t
u
r
n

r
e
s
o
l
v
e
s

i
t
s

o
w
n

m
o
d
e
l

f
r
o
m

t
h
e

c
o
n
v
e
r
s
a
t
i
o
n
'
s

r
e
c
o
r
d
.

"
"
"

f
r
o
m

_
_
f
u
t
u
r
e
_
_

i
m
p
o
r
t

a
n
n
o
t
a
t
i
o
n
s

f
r
o
m

t
y
p
i
n
g

i
m
p
o
r
t

A
n
y

f
r
o
m

b
e
r
g
_
a
g
e
n
t
s
.
c
o
r
e
.
h
a
r
n
e
s
s
.
h
a
r
n
e
s
s

i
m
p
o
r
t

H
a
r
n
e
s
s

#
:

T
h
e

o
n
e

i
n
f
e
r
e
n
c
e
-
f
r
e
e

r
e
g
i
s
t
r
y

t
h
i
s

p
r
o
c
e
s
s

s
h
a
r
e
s
.

_
S
H
A
R
E
D
:

d
i
c
t
[
s
t
r
,

A
n
y
]

=

{
}

d
e
f

s
h
a
r
e
d
_
h
a
r
n
e
s
s
(
)

-
>

H
a
r
n
e
s
s
:

"
"
"
T
h
e

o
n
e

r
e
g
i
s
t
r
y

t
h
i
s

p
r
o
c
e
s
s

s
h
a
r
e
s
,

b
u
i
l
t

o
n
c
e
.

:
r
e
t
u
r
n
:

T
h
e

s
h
a
r
e
d

r
e
g
i
s
t
r
y
.

"
"
"

r
e
g
i
s
t
r
y

=

_
S
H
A
R
E
D
.
g
e
t
(
"
r
e
g
i
s
t
r
y
"
)

i
f

r
e
g
i
s
t
r
y

i
s

N
o
n
e
:

r
e
g
i
s
t
r
y

=

H
a
r
n
e
s
s
(
)

_
S
H
A
R
E
D
[
"
r
e
g
i
s
t
r
y
"
]

=

r
e
g
i
s
t
r
y

r
e
t
u
r
n

r
e
g
i
s
t
r
y

