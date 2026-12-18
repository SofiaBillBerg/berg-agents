
#

B
e
r
g

A
g
e
n
t
s

i
s

a

s
o
p
h
i
s
t
i
c
a
t
e
d

m
u
l
t
i
-
a
g
e
n
t

s
y
s
t
e
m

b
u
i
l
t

w
i
t
h

a

m
o
d
u
l
a
r
,

e
x
t
e
n
s
i
b
l
e

a
r
c
h
i
t
e
c
t
u
r
e
.

#

T
h
e

s
y
s
t
e
m

f
o
l
l
o
w
s

a

h
a
r
n
e
s
s
-
b
a
s
e
d

e
x
e
c
u
t
i
o
n

m
o
d
e
l

w
i
t
h

m
u
l
t
i
p
l
e

s
p
e
c
i
a
l
i
z
e
d

a
g
e
n
t
s

w
o
r
k
i
n
g

t
o
g
e
t
h
e
r
.

#

#

C
o
p
y
r
i
g
h
t

(
C
)

2
0
2
6

S
o
f
i
a

B
i
l
l
g
e
r

B
e
r
g
s
t
r
ö
m

<
s
o
f
i
a
.
b
i
l
l
g
e
r
.
b
e
r
g
s
t
r
o
m
@
g
m
a
i
l
.
c
o
m
>

#

#

T
h
i
s

p
r
o
g
r
a
m

i
s

f
r
e
e

s
o
f
t
w
a
r
e
:

y
o
u

c
a
n

r
e
d
i
s
t
r
i
b
u
t
e

i
t

a
n
d
/
o
r

m
o
d
i
f
y

#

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

t
e
r
m
s

o
f

t
h
e

G
N
U

A
f
f
e
r
o

G
e
n
e
r
a
l

P
u
b
l
i
c

L
i
c
e
n
s
e

a
s

#

p
u
b
l
i
s
h
e
d

b
y

t
h
e

F
r
e
e

S
o
f
t
w
a
r
e

F
o
u
n
d
a
t
i
o
n
,

e
i
t
h
e
r

v
e
r
s
i
o
n

3

o
f

t
h
e

#

L
i
c
e
n
s
e
,

o
r

(
a
t

y
o
u
r

o
p
t
i
o
n
)

a
n
y

l
a
t
e
r

v
e
r
s
i
o
n
.

#

#

T
h
i
s

p
r
o
g
r
a
m

i
s

d
i
s
t
r
i
b
u
t
e
d

i
n

t
h
e

h
o
p
e

t
h
a
t

i
t

w
i
l
l

b
e

u
s
e
f
u
l
,

#

b
u
t

W
I
T
H
O
U
T

A
N
Y

W
A
R
R
A
N
T
Y
;

w
i
t
h
o
u
t

e
v
e
n

t
h
e

i
m
p
l
i
e
d

w
a
r
r
a
n
t
y

o
f

#

M
E
R
C
H
A
N
T
A
B
I
L
I
T
Y

o
r

F
I
T
N
E
S
S

F
O
R

A

P
A
R
T
I
C
U
L
A
R

P
U
R
P
O
S
E
.

S
e
e

t
h
e

#

G
N
U

A
f
f
e
r
o

G
e
n
e
r
a
l

P
u
b
l
i
c

L
i
c
e
n
s
e

f
o
r

m
o
r
e

d
e
t
a
i
l
s
.

#

#

Y
o
u

s
h
o
u
l
d

h
a
v
e

r
e
c
e
i
v
e
d

a

c
o
p
y

o
f

t
h
e

G
N
U

A
f
f
e
r
o

G
e
n
e
r
a
l

P
u
b
l
i
c

L
i
c
e
n
s
e

#

a
l
o
n
g

w
i
t
h

t
h
i
s

p
r
o
g
r
a
m
.

I
f

n
o
t
,

s
e
e

<
h
t
t
p
s
:
/
/
g
n
u
.
o
r
g
/
l
i
c
e
n
s
e
s
/
a
g
p
l
-
3
.
0
.
h
t
m
l
>
.

"
"
"
F
a
s
t
A
P
I

a
p
p
l
i
c
a
t
i
o
n

f
a
c
t
o
r
y

f
o
r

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

B
u
i
l
d
s

t
h
e

w
e
b

a
p
p
l
i
c
a
t
i
o
n

a
r
o
u
n
d

o
n
e

i
n
j
e
c
t
e
d

h
a
r
n
e
s
s
:

r
o
u
t
e
s

i
n

:
m
o
d
:
`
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
u
i
.
r
o
u
t
e
s
`
,

s
e
s
s
i
o
n

s
t
a
t
e

i
n

:
m
o
d
:
`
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
u
i
.
s
e
s
s
i
o
n
s
`
,

s
c
h
e
m
a
s

i
n

:
m
o
d
:
`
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
u
i
.
s
c
h
e
m
a
s
`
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

i
m
p
o
r
t

a
s
y
n
c
i
o

f
r
o
m

c
o
l
l
e
c
t
i
o
n
s
.
a
b
c

i
m
p
o
r
t

A
s
y
n
c
G
e
n
e
r
a
t
o
r

f
r
o
m

c
o
n
t
e
x
t
l
i
b

i
m
p
o
r
t

a
s
y
n
c
c
o
n
t
e
x
t
m
a
n
a
g
e
r

f
r
o
m

p
a
t
h
l
i
b

i
m
p
o
r
t

P
a
t
h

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
a
g
e
n
t
_
u
t
i
l
i
t
i
e
s
.
a
g
e
n
t
_
c
a
r
d

i
m
p
o
r
t

D
E
F
A
U
L
T
_
A
G
E
N
T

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
n
f
i
g
.
s
e
t
t
i
n
g
s

i
m
p
o
r
t

g
e
t
_
s
e
t
t
i
n
g
s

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
,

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
p
r
o
v
i
d
e
r
s
.
r
e
g
i
s
t
r
y

i
m
p
o
r
t

r
e
s
o
l
v
e
_
d
e
f
a
u
l
t
_
m
o
d
e
l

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
u
i
.
r
o
u
t
e
s

i
m
p
o
r
t

c
r
e
a
t
e
_
r
o
u
t
e
r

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
u
i
.
s
e
s
s
i
o
n
s

i
m
p
o
r
t

S
e
s
s
i
o
n
M
a
n
a
g
e
r

f
r
o
m

f
a
s
t
a
p
i

i
m
p
o
r
t

F
a
s
t
A
P
I
,

H
T
T
P
E
x
c
e
p
t
i
o
n

f
r
o
m

f
a
s
t
a
p
i
.
m
i
d
d
l
e
w
a
r
e
.
c
o
r
s

i
m
p
o
r
t

C
O
R
S
M
i
d
d
l
e
w
a
r
e

f
r
o
m

f
a
s
t
a
p
i
.
r
e
s
p
o
n
s
e
s

i
m
p
o
r
t

F
i
l
e
R
e
s
p
o
n
s
e

f
r
o
m

l
o
g
u
r
u

i
m
p
o
r
t

l
o
g
g
e
r

#

T
h
e

`
`
P
e
e
r
s
`
`

c
a
p
a
b
i
l
i
t
y
'
s

m
e
s
s
a
g
e

p
a
r
t
,

i
m
p
o
r
t
e
d

b
e
f
o
r
e

a
n
y

o
t
h
e
r

b
e
r
g

#

i
m
p
o
r
t
:

a

s
t
o
r
e
d

m
e
s
s
a
g
e

t
h
a
t

c
a
r
r
i
e
s

o
n
e

d
e
s
e
r
i
a
l
i
z
e
s

t
h
r
o
u
g
h

a

r
e
g
i
s
t
r
y

#

t
h
a
t

m
u
s
t

a
l
r
e
a
d
y

k
n
o
w

t
h
e

c
l
a
s
s
,

a
n
d

p
y
d
a
n
t
i
c
-
a
i

c
a
c
h
e
s

a

s
e
r
i
a
l
i
z
e
r

b
u
i
l
t

#

b
e
f
o
r
e

t
h
e

c
l
a
s
s

e
x
i
s
t
e
d

-

s
o

a

l
a
t
e

i
m
p
o
r
t

i
s

s
i
l
e
n
t
l
y

t
o
o

l
a
t
e
.

I
m
p
o
r
t
i
n
g

#

a
h
e
a
d

o
f

`
r
o
u
t
e
s
`

(
w
h
i
c
h

b
u
i
l
d
s

s
e
r
i
a
l
i
z
e
r
s
)

i
s

w
h
a
t

m
a
k
e
s

t
h
e

c
l
a
s
s

k
n
o
w
n

#

f
r
o
m

t
h
e

f
i
r
s
t

r
e
a
d
,

n
o
t

o
n
l
y

a
f
t
e
r

o
n
e
.

f
r
o
m

p
y
d
a
n
t
i
c
_
a
i
_
h
a
r
n
e
s
s
.
p
e
e
r
s

i
m
p
o
r
t

P
e
e
r
M
e
s
s
a
g
e
P
a
r
t
,

r
e
a
d
_
p
e
e
r
_
m
e
s
s
a
g
e

#

r
u
f
f
:

i
g
n
o
r
e
[
u
n
u
s
e
d
-
i
m
p
o
r
t
]

-

r
e
g
i
s
t
r
a
t
i
o
n
,

n
o
t

u
s
e

#
:

T
h
e

`
`
P
e
e
r
s
`
`

c
a
p
a
b
i
l
i
t
y
'
s

m
e
s
s
a
g
e

p
a
r
t
,

i
m
p
o
r
t
e
d

a
t

a
p
p

c
o
n
s
t
r
u
c
t
i
o
n

#
:

s
o

i
t

i
s

r
e
g
i
s
t
e
r
e
d

b
e
f
o
r
e

a
n
y
t
h
i
n
g

d
e
s
e
r
i
a
l
i
z
e
s

a

s
t
o
r
e
d

m
e
s
s
a
g
e
.

#
:

A

s
e
s
s
i
o
n

t
h
a
t

r
e
c
e
i
v
e
d

a

p
e
e
r

m
e
s
s
a
g
e

h
o
l
d
s

o
n
e
,

a
n
d

w
i
t
h
o
u
t

t
h
e

#
:

c
l
a
s
s

i
n

t
h
e

r
e
g
i
s
t
r
y

p
y
d
a
n
t
i
c
-
a
i

f
a
l
l
s

b
a
c
k

t
o

#
:

`
`
U
n
k
n
o
w
n
C
a
p
a
b
i
l
i
t
y
P
a
r
t
`
`

a
n
d

w
a
r
n
s

o
n

e
v
e
r
y

r
e
a
d

-

w
h
i
c
h

i
s

w
h
a
t

t
h
e

#
:

s
e
s
s
i
o
n
s

e
n
d
p
o
i
n
t

d
i
d

f
o
r

e
v
e
r
y

t
r
a
n
s
c
r
i
p
t

t
h
a
t

h
a
d

b
e
e
n

m
e
s
s
a
g
e
d
.

d
e
f

_
p
l
u
g
i
n
_
a
s
s
e
t
_
f
i
l
e
(
f
o
l
d
e
r
:

s
t
r
,

p
a
t
h
:

s
t
r
)

-
>

P
a
t
h

|

N
o
n
e
:

"
"
"
O
n
e

a
s
s
e
t

i
n
s
i
d
e

a

p
l
u
g
i
n
'
s

o
w
n

f
o
l
d
e
r
,

o
r

N
o
n
e

w
h
e
n

i
t

i
s

n
o
t

t
h
e
r
e
.

K
e
p
t

o
u
t

o
f

t
h
e

h
a
n
d
l
e
r

s
o

t
h
e

b
l
o
c
k
i
n
g

p
a
t
h
l
i
b

w
o
r
k

r
u
n
s

o
n

a

w
o
r
k
e
r

t
h
r
e
a
d
,

a
n
d

s
o

t
h
e

c
o
n
t
a
i
n
m
e
n
t

r
u
l
e

—

a

c
l
i
e
n
t
-
s
u
p
p
l
i
e
d

`
`
.
.
/
`
`

m
u
s
t

n
o
t

r
e
a
d

o
u
t
s
i
d
e

t
h
e

p
l
u
g
i
n
'
s

f
o
l
d
e
r

—

i
s

c
h
e
c
k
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
.

:
p
a
r
a
m

f
o
l
d
e
r
:

T
h
e

p
l
u
g
i
n
'
s

a
s
s
e
t

f
o
l
d
e
r
,

f
r
o
m

i
t
s

m
a
n
i
f
e
s
t
.

:
p
a
r
a
m

p
a
t
h
:

A
s
s
e
t

p
a
t
h

i
n
s
i
d
e

i
t
,

a
s

t
h
e

c
l
i
e
n
t

a
s
k
e
d

f
o
r

i
t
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

r
e
s
o
l
v
e
d

f
i
l
e
,

o
r

N
o
n
e

w
h
e
n

m
i
s
s
i
n
g

o
r

o
u
t
s
i
d
e
.

"
"
"

r
o
o
t

=

P
a
t
h
(
f
o
l
d
e
r
)
.
r
e
s
o
l
v
e
(
)

c
a
n
d
i
d
a
t
e

=

(
r
o
o
t

/

p
a
t
h
)
.
r
e
s
o
l
v
e
(
)

i
f

c
a
n
d
i
d
a
t
e
.
i
s
_
f
i
l
e
(
)

a
n
d

r
o
o
t

i
n

c
a
n
d
i
d
a
t
e
.
p
a
r
e
n
t
s
:

r
e
t
u
r
n

c
a
n
d
i
d
a
t
e

r
e
t
u
r
n

N
o
n
e

d
e
f

_
r
e
g
i
s
t
e
r
_
p
l
u
g
i
n
_
a
s
s
e
t
_
r
o
u
t
e
(
a
p
p
:

A
n
y
)

-
>

N
o
n
e
:

"
"
"
S
e
r
v
e

e
a
c
h

p
l
u
g
i
n
'
s

b
u
i
l
t

U
I

b
u
n
d
l
e

f
r
o
m

t
h
e

p
l
u
g
i
n
'
s

O
W
N

f
o
l
d
e
r
.

O
n
e

r
o
u
t
e
,

n
o
t

o
n
e

s
t
a
t
i
c

m
o
u
n
t
:

t
h
e

p
l
u
g
i
n
'
s

r
e
g
i
s
t
r
y

e
n
t
r
y

n
a
m
e
s

t
h
e

f
o
l
d
e
r

i
t
s

m
a
n
i
f
e
s
t

l
i
v
e
s

i
n
,

a
n
d

t
h
a
t

f
o
l
d
e
r

i
s

w
h
e
r
e

t
h
e

m
a
n
i
f
e
s
t

s
a
y
s

t
h
e

b
u
i
l
t

b
u
n
d
l
e

s
i
t
s

(
`
`
u
i
.
e
n
t
r
y
`
`
)
.

T
h
e

h
o
s
t

t
h
e
r
e
f
o
r
e

k
n
o
w
s

n
o

p
l
u
g
i
n
'
s

l
o
c
a
t
i
o
n

—

a

p
l
u
g
i
n

f
o
u
n
d

i
n

a

c
h
e
c
k
o
u
t

d
i
r
e
c
t
o
r
y

a
n
d

a

p
l
u
g
i
n

i
n
s
t
a
l
l
e
d

a
s

a

p
a
c
k
a
g
e

a
r
e

s
e
r
v
e
d

b
y

t
h
e

s
a
m
e

c
o
d
e
,

a
n
d

i
n
s
t
a
l
l
i
n
g

a

p
l
u
g
i
n

n
e
e
d
s

n
o

h
o
s
t

c
h
a
n
g
e
.

A

r
o
u
t
e

r
a
t
h
e
r

t
h
a
n

a

m
o
u
n
t

b
e
c
a
u
s
e

m
o
u
n
t
s

a
r
e

m
a
t
c
h
e
d

i
n

r
e
g
i
s
t
r
a
t
i
o
n

o
r
d
e
r
:

t
h
i
s

m
u
s
t

b
e

r
e
g
i
s
t
e
r
e
d

b
e
f
o
r
e

t
h
e

`
`
/
`
`

c
a
t
c
h
-
a
l
l
,

a
n
d

t
h
e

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

o
n
l
y

w
a
r
m

a
f
t
e
r

t
h
e

l
i
f
e
s
p
a
n

r
u
n
s
,

w
h
i
c
h

i
s

l
a
t
e
r

t
h
a
n

a
n
y

m
o
u
n
t

c
o
u
l
d

b
e

a
d
d
e
d
.

"
"
"

a
s
y
n
c

d
e
f

p
l
u
g
i
n
_
a
s
s
e
t
(
p
l
u
g
i
n
_
i
d
:

s
t
r
,

p
a
t
h
:

s
t
r
)

-
>

A
n
y
:

"
"
"
O
n
e

f
i
l
e

f
r
o
m

o
n
e

p
l
u
g
i
n
'
s

d
e
c
l
a
r
e
d

a
s
s
e
t

f
o
l
d
e
r
.

:
p
a
r
a
m

p
l
u
g
i
n
_
i
d
:

P
l
u
g
i
n

i
d

f
r
o
m

t
h
e

U
R
L
.

:
p
a
r
a
m

p
a
t
h
:

A
s
s
e
t

p
a
t
h

i
n
s
i
d
e

t
h
e

p
l
u
g
i
n
'
s

f
o
l
d
e
r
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

f
i
l
e
,

o
r

4
0
4

w
h
e
n

i
t

d
o
e
s

n
o
t

e
x
i
s
t
.

"
"
"

f
r
o
m

p
l
u
g
i
n
_
s
y
s
t
e
m

i
m
p
o
r
t

g
e
t
_
p
l
u
g
i
n
_
m
a
n
a
g
e
r

t
r
y
:

m
a
n
a
g
e
r

=

g
e
t
_
p
l
u
g
i
n
_
m
a
n
a
g
e
r
(
)

e
x
c
e
p
t

R
u
n
t
i
m
e
E
r
r
o
r

a
s

e
x
c
:

r
a
i
s
e

H
T
T
P
E
x
c
e
p
t
i
o
n
(
s
t
a
t
u
s
_
c
o
d
e
=
5
0
3
,

d
e
t
a
i
l
=
s
t
r
(
e
x
c
)
)

f
r
o
m

e
x
c

e
n
t
r
y

=

m
a
n
a
g
e
r
.
r
e
g
i
s
t
r
y
.
g
e
t
(
p
l
u
g
i
n
_
i
d
)

f
o
l
d
e
r

=

g
e
t
a
t
t
r
(
e
n
t
r
y
.
m
e
t
a
d
a
t
a
,

"
p
a
t
h
"
,

N
o
n
e
)

i
f

e
n
t
r
y

e
l
s
e

N
o
n
e

i
f

f
o
l
d
e
r

i
s

N
o
n
e
:

r
a
i
s
e

H
T
T
P
E
x
c
e
p
t
i
o
n
(

s
t
a
t
u
s
_
c
o
d
e
=
4
0
4
,

d
e
t
a
i
l
=
f
"
P
l
u
g
i
n

'
{
p
l
u
g
i
n
_
i
d
}
'

i
s

n
o
t

l
o
a
d
e
d

o
r

s
h
i
p
s

n
o

a
s
s
e
t
s
"
,

)

c
a
n
d
i
d
a
t
e

=

a
w
a
i
t

a
s
y
n
c
i
o
.
t
o
_
t
h
r
e
a
d
(
_
p
l
u
g
i
n
_
a
s
s
e
t
_
f
i
l
e
,

f
o
l
d
e
r
,

p
a
t
h
)

i
f

c
a
n
d
i
d
a
t
e

i
s

N
o
n
e
:

r
a
i
s
e

H
T
T
P
E
x
c
e
p
t
i
o
n
(

s
t
a
t
u
s
_
c
o
d
e
=
4
0
4
,

d
e
t
a
i
l
=
f
"
N
o

a
s
s
e
t

'
{
p
a
t
h
}
'

o
n

p
l
u
g
i
n

{
p
l
u
g
i
n
_
i
d
}
"
,

)

r
e
t
u
r
n

F
i
l
e
R
e
s
p
o
n
s
e
(
c
a
n
d
i
d
a
t
e
,

h
e
a
d
e
r
s
=
{
"
C
a
c
h
e
-
C
o
n
t
r
o
l
"
:

"
n
o
-
c
a
c
h
e
"
}
)

a
p
p
.
a
d
d
_
a
p
i
_
r
o
u
t
e
(

"
/
b
e
r
g
-
p
l
u
g
i
n
s
/
{
p
l
u
g
i
n
_
i
d
}
/
{
p
a
t
h
:
p
a
t
h
}
"
,

p
l
u
g
i
n
_
a
s
s
e
t
,

m
e
t
h
o
d
s
=
[
"
G
E
T
"
]
,

n
a
m
e
=
"
b
e
r
g
-
p
l
u
g
i
n
s
"
,

)

l
o
g
g
e
r
.
i
n
f
o
(
"
P
l
u
g
i
n

U
I

a
s
s
e
t
s

s
e
r
v
e
d

p
e
r

p
l
u
g
i
n

a
t

/
b
e
r
g
-
p
l
u
g
i
n
s
/
<
i
d
>
/
"
)

d
e
f

_
c
h
a
i
n
_
s
t
r
e
a
m
_
s
h
u
t
d
o
w
n
_
o
n
_
s
i
g
n
a
l
(
)

-
>

N
o
n
e
:

"
"
"
E
n
d

l
i
v
e

S
S
E

s
t
r
e
a
m
s

o
n

S
I
G
T
E
R
M
/
S
I
G
I
N
T
,

b
e
f
o
r
e

u
v
i
c
o
r
n
'
s

w
a
i
t
.

U
v
i
c
o
r
n

c
a
n
c
e
l
s

s
t
r
e
a
m

t
a
s
k
s

w
h
e
n

i
t
s

g
r
a
c
e
f
u
l
-
s
h
u
t
d
o
w
n

t
i
m
e
o
u
t

e
x
p
i
r
e
s
,

a
n
d

l
i
f
e
s
p
a
n

s
h
u
t
d
o
w
n

—

t
h
e

u
s
u
a
l

p
l
a
c
e

t
o

s
e
t

t
h
e

f
l
a
g

t
h
e

s
t
r
e
a
m
s

p
o
l
l

—

r
u
n
s

o
n
l
y

A
F
T
E
R

t
h
a
t

w
a
i
t
.

C
h
a
i
n
i
n
g

t
h
e

s
i
g
n
a
l

h
a
n
d
l
e
r

s
e
t
s

t
h
e

f
l
a
g

f
i
r
s
t
,

s
o

s
t
r
e
a
m
s

e
n
d

i
n
s
i
d
e

t
h
e

w
i
n
d
o
w

a
n
d

s
h
u
t
d
o
w
n

l
o
g
s

n
o

c
a
n
c
e
l
l
a
t
i
o
n
.

G
u
a
r
d
e
d

t
o

r
e
a
l

s
e
r
v
e
s

(
`
`
B
E
R
G
_
U
V
I
C
O
R
N
_
S
E
R
V
E
`
`
,

s
e
t

b
y

`
`
B
e
r
g
A
g
e
n
t
s
A
p
p
.
s
e
r
v
e
`
`
)

s
o

t
e
s
t
s

d
r
i
v
i
n
g

t
h
e

a
p
p

i
n
-
p
r
o
c
e
s
s

n
e
v
e
r

g
e
t

t
h
e
i
r

s
i
g
n
a
l

h
a
n
d
l
e
r
s

r
e
p
l
a
c
e
d
.

"
"
"

i
m
p
o
r
t

o
s

i
m
p
o
r
t

s
i
g
n
a
l

i
f

n
o
t

o
s
.
e
n
v
i
r
o
n
.
g
e
t
(
"
B
E
R
G
_
U
V
I
C
O
R
N
_
S
E
R
V
E
"
)
:

r
e
t
u
r
n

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
u
i

i
m
p
o
r
t

l
i
v
e
_
r
u
n

a
s

_
l
i
v
e
_
r
u
n

l
o
o
p

=

a
s
y
n
c
i
o
.
g
e
t
_
r
u
n
n
i
n
g
_
l
o
o
p
(
)

d
e
f

_
o
n
_
s
i
g
n
a
l
(
s
i
g
n
u
m
:

i
n
t
,

p
r
e
v
i
o
u
s
:

A
n
y
)

-
>

N
o
n
e
:

"
"
"
S
e
t

t
h
e

s
t
r
e
a
m

f
l
a
g
,

t
h
e
n

h
a
n
d

o
v
e
r

t
o

u
v
i
c
o
r
n
'
s

h
a
n
d
l
e
r
.

:
p
a
r
a
m

s
i
g
n
u
m
:

T
h
e

s
i
g
n
a
l

r
e
c
e
i
v
e
d
.

:
p
a
r
a
m

p
r
e
v
i
o
u
s
:

T
h
e

h
a
n
d
l
e
r

u
v
i
c
o
r
n

i
n
s
t
a
l
l
e
d
,

o
r

N
o
n
e
.

"
"
"

_
l
i
v
e
_
r
u
n
.
r
e
q
u
e
s
t
_
l
i
v
e
_
s
t
r
e
a
m
_
s
h
u
t
d
o
w
n
(
)

i
f

c
a
l
l
a
b
l
e
(
p
r
e
v
i
o
u
s
)
:

p
r
e
v
i
o
u
s
(
s
i
g
n
u
m
,

N
o
n
e
)

f
o
r

s
i
g
n
u
m

i
n

(
s
i
g
n
a
l
.
S
I
G
T
E
R
M
,

s
i
g
n
a
l
.
S
I
G
I
N
T
)
:

p
r
e
v
i
o
u
s

=

s
i
g
n
a
l
.
g
e
t
s
i
g
n
a
l
(
s
i
g
n
u
m
)

l
o
o
p
.
a
d
d
_
s
i
g
n
a
l
_
h
a
n
d
l
e
r
(
s
i
g
n
u
m
,

_
o
n
_
s
i
g
n
a
l
,

s
i
g
n
u
m
,

p
r
e
v
i
o
u
s
)

@
a
s
y
n
c
c
o
n
t
e
x
t
m
a
n
a
g
e
r

a
s
y
n
c

d
e
f

_
l
i
f
e
s
p
a
n
(
a
p
p
:

F
a
s
t
A
P
I
)

-
>

A
s
y
n
c
G
e
n
e
r
a
t
o
r
[
N
o
n
e
,

N
o
n
e
]
:

"
"
"
W
a
r
m

t
h
e

p
l
u
g
i
n

t
o
o
l

c
a
c
h
e
,

t
h
e
n

s
t
a
r
t

t
h
e

d
u
r
a
b
l
e

t
u
r
n

h
o
s
t
.

F
a
i
l
u
r
e
-
i
s
o
l
a
t
e
d
:

p
l
u
g
i
n

e
r
r
o
r
s

o
n
l
y

l
o
g
,

t
h
e

s
e
r
v
e
r

a
l
w
a
y
s

s
t
a
r
t
s
.

T
h
r
e
e

I
N
D
E
P
E
N
D
E
N
T

t
r
y

b
l
o
c
k
s
,

n
o
t

o
n
e
.

S
p
e
c
-
a
g
e
n
t

r
e
g
i
s
t
r
a
t
i
o
n

u
s
e
d

t
o

s
i
t

i
n
s
i
d
e

t
h
e

p
l
u
g
i
n

b
l
o
c
k
'
s

`
`
t
r
y
`
`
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

f
a
i
l
u
r
e

—

w
h
i
c
h

i
s

w
h
a
t

h
a
p
p
e
n
e
d

w
h
i
l
e

e
v
e
r
y

p
l
u
g
i
n

f
a
i
l
e
d

t
o

l
o
a
d

—

s
k
i
p
p
e
d

i
t
,

a
n
d

n
o

u
s
e
r
-
i
n
s
t
a
l
l
e
d

a
g
e
n
t

w
a
s

r
e
g
i
s
t
e
r
e
d

a
t

a
l
l
.

T
h
e

c
h
a
t

e
n
d
p
o
i
n
t

t
h
e
n

a
n
s
w
e
r
e
d

`
`
K
e
y
E
r
r
o
r
:

U
n
k
n
o
w
n

a
g
e
n
t

'
m
a
s
t
e
r
-
a
g
e
n
t
'
`
`

f
o
r

a
n

a
g
e
n
t

t
h
e

U
I

w
a
s

o
f
f
e
r
i
n
g
,

a
n
d

t
h
e

o
n
l
y

h
i
n
t

w
a
s

a

`
`
P
l
u
g
i
n

w
a
r
m
u
p

s
k
i
p
p
e
d
`
`

w
a
r
n
i
n
g

t
h
a
t

n
a
m
e
d

a

d
i
f
f
e
r
e
n
t

p
r
o
b
l
e
m
.

A

u
s
e
r
'
s

o
w
n

a
g
e
n
t

m
u
s
t

n
o
t

s
h
a
r
e

a

f
a
t
e

w
i
t
h

t
h
e

p
l
u
g
i
n

s
y
s
t
e
m
.

"
"
"

_
c
h
a
i
n
_
s
t
r
e
a
m
_
s
h
u
t
d
o
w
n
_
o
n
_
s
i
g
n
a
l
(
)

t
r
y
:

f
r
o
m

p
l
u
g
i
n
_
s
y
s
t
e
m

i
m
p
o
r
t

(

e
n
s
u
r
e
_
p
l
u
g
i
n
_
s
y
s
t
e
m
_
r
e
a
d
y
,

g
e
t
_
p
l
u
g
i
n
_
t
o
o
l
s
_
f
o
r
,

)

a
w
a
i
t

e
n
s
u
r
e
_
p
l
u
g
i
n
_
s
y
s
t
e
m
_
r
e
a
d
y
(
)

#

R
e
p
o
r
t

o
n
l
y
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
l
e
'
s

t
o
o
l

c
o
u
n
t

s
a
y
s

t
h
e

m
a
n
a
g
e
r

c
a
m
e

#

u
p

w
i
t
h

p
l
u
g
i
n
s

l
o
a
d
e
d
.

N
e
v
e
r

r
a
i
s
e

—

t
h
e

s
e
r
v
e
r

m
u
s
t

s
t
a
r
t
.

t
o
o
l
s

=

a
w
a
i
t

g
e
t
_
p
l
u
g
i
n
_
t
o
o
l
s
_
f
o
r
(
"
c
h
a
t
"
)

l
o
g
g
e
r
.
i
n
f
o
(
"
P
l
u
g
i
n

t
o
o
l
s

w
a
r
m
e
d
:

{
}

t
o
o
l
s
"
,

l
e
n
(
t
o
o
l
s
)
)

e
x
c
e
p
t

E
x
c
e
p
t
i
o
n

a
s

e
x
c
:

l
o
g
g
e
r
.
w
a
r
n
i
n
g
(
"
P
l
u
g
i
n

w
a
r
m
u
p

s
k
i
p
p
e
d
:

{
}
"
,

e
x
c
)

#

D
e
c
l
a
r
a
t
i
v
e

a
g
e
n
t
s

(
.
b
e
r
g
-
a
g
e
n
t
s
/
a
g
e
n
t
s
/
*
.
y
a
m
l
)

j
o
i
n

t
h
e

h
a
r
n
e
s
s

#

r
e
g
i
s
t
r
y

s
o

/
a
p
i
/
a
g
e
n
t
s

l
i
s
t
s

t
h
e
m

a
n
d

/
a
p
i
/
a
g
e
n
t
s
/
a
c
t
i
v
e

s
e
l
e
c
t
s

#

t
h
e
m
.

F
a
i
l
u
r
e
-
i
s
o
l
a
t
e
d

b
y

d
e
s
i
g
n
:

a

m
a
l
f
o
r
m
e
d

s
p
e
c

i
s

l
o
g
g
e
d

a
n
d

#

s
k
i
p
p
e
d
,

n
e
v
e
r

a
l
l
o
w
e
d

t
o

s
t
o
p

t
h
e

s
e
r
v
e
r
.

t
r
y
:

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
a
g
e
n
t
_
u
t
i
l
i
t
i
e
s
.
s
p
e
c
s

i
m
p
o
r
t

r
e
g
i
s
t
e
r
_
s
p
e
c
_
a
g
e
n
t
s

r
e
g
i
s
t
e
r
_
s
p
e
c
_
a
g
e
n
t
s
(
a
p
p
.
s
t
a
t
e
.
h
a
r
n
e
s
s
)

e
x
c
e
p
t

E
x
c
e
p
t
i
o
n

a
s

e
x
c
:

l
o
g
g
e
r
.
w
a
r
n
i
n
g
(
"
S
p
e
c

a
g
e
n
t

r
e
g
i
s
t
r
a
t
i
o
n

s
k
i
p
p
e
d
:

{
}
"
,

e
x
c
)

#

R
u
n
t
i
m
e

c
a
p
a
b
i
l
i
t
y

a
u
t
h
o
r
i
n
g
:

t
h
e

c
h
a
t

e
n
d
p
o
i
n
t

n
e
e
d
s

t
h
e

l
i
v
e

#

i
n
s
t
a
n
c
e

t
o

i
n
j
e
c
t

s
t
o
r
e
.
l
o
a
d
_
a
c
t
i
v
e
(
)

i
n
t
o

e
v
e
r
y

r
u
n
,

s
o

i
t

i
s

#

h
e
l
d

o
n

a
p
p

s
t
a
t
e

r
a
t
h
e
r

t
h
a
n

r
e
b
u
i
l
t

p
e
r

r
e
q
u
e
s
t
.

t
r
y
:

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
a
g
e
n
t
s
.
b
u
i
l
d

i
m
p
o
r
t

a
u
t
h
o
r
e
d
_
c
a
p
a
b
i
l
i
t
i
e
s
_
d
i
r

f
r
o
m

p
y
d
a
n
t
i
c
_
a
i
_
h
a
r
n
e
s
s
.
c
a
p
a
b
i
l
i
t
y
_
c
r
e
a
t
i
o
n

i
m
p
o
r
t

C
a
p
a
b
i
l
i
t
y
C
r
e
a
t
i
o
n

a
p
p
.
s
t
a
t
e
.
a
u
t
h
o
r
e
d
_
c
a
p
a
b
i
l
i
t
i
e
s

=

C
a
p
a
b
i
l
i
t
y
C
r
e
a
t
i
o
n
(

d
i
r
e
c
t
o
r
y
=
a
u
t
h
o
r
e
d
_
c
a
p
a
b
i
l
i
t
i
e
s
_
d
i
r
(
)

)

e
x
c
e
p
t

E
x
c
e
p
t
i
o
n

a
s

e
x
c
:

l
o
g
g
e
r
.
w
a
r
n
i
n
g
(
"
C
a
p
a
b
i
l
i
t
y

a
u
t
h
o
r
i
n
g

s
k
i
p
p
e
d
:

{
}
"
,

e
x
c
)

#

S
h
a
r
e
d

C
o
n
t
e
x
t

s
e
e
d
i
n
g
:

a

s
e
c
t
i
o
n

n
a
m
e
d

i
n

S
E
C
T
I
O
N
S

w
i
t
h

n
o

f
i
l
e

#

b
e
h
i
n
d

i
t

i
s

a

n
a
m
e
,

n
o
t

a

p
l
a
c
e

—

t
h
e

p
r
o
m
p
t

t
e
l
l
s

t
h
e

a
g
e
n
t

t
o

#

r
e
c
o
r
d

l
e
a
r
n
i
n
g
s

a
n
d

t
h
e
r
e

i
s

n
o
w
h
e
r
e

f
o
r

o
n
e

t
o

l
a
n
d
.

S
e
e
d
s

t
h
e

#

E
M
P
T
Y

s
h
a
p
e

i
n
t
o

t
h
e

p
r
o
j
e
c
t

l
a
y
e
r

o
n
l
y

(
t
h
e

g
u
a
r
d

i
n

s
e
e
d
_
m
i
s
s
i
n
g

#

r
e
f
u
s
e
s

t
h
e

g
l
o
b
a
l

f
a
l
l
b
a
c
k
)
.

I
d
e
m
p
o
t
e
n
t
,

a
n
d

n
e
v
e
r

t
o
u
c
h
e
s

a

f
i
l
e

#

t
h
a
t

a
l
r
e
a
d
y

e
x
i
s
t
s
.

t
r
y
:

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
s
h
a
r
e
d
_
c
o
n
t
e
x
t

i
m
p
o
r
t

S
h
a
r
e
d
C
o
n
t
e
x
t

s
e
e
d
e
d

=

S
h
a
r
e
d
C
o
n
t
e
x
t
.
r
e
s
o
l
v
e
(
N
o
n
e
)
.
s
e
e
d
_
m
i
s
s
i
n
g
(
)

i
f

s
e
e
d
e
d
:

l
o
g
g
e
r
.
i
n
f
o
(
"
S
h
a
r
e
d

C
o
n
t
e
x
t

s
e
e
d
e
d
:

{
}
"
,

"
,

"
.
j
o
i
n
(
s
e
e
d
e
d
)
)

e
x
c
e
p
t

E
x
c
e
p
t
i
o
n

a
s

e
x
c
:

l
o
g
g
e
r
.
w
a
r
n
i
n
g
(
"
S
h
a
r
e
d

C
o
n
t
e
x
t

s
e
e
d
i
n
g

s
k
i
p
p
e
d
:

{
}
"
,

e
x
c
)

#

T
h
e

P
o
s
t
g
r
e
s

c
o
n
n
e
c
t
i
o
n

t
h
e

s
t
o
r
e
s

s
h
a
r
e
:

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

s
t
o
r
e
,

#

t
h
e

s
t
e
p

s
t
o
r
e

a
n
d

g
u
a
r
d
-
p
r
o
g
r
e
s
s

t
a
b
l
e
s
.

T
h
e

d
u
r
a
b
l
e

#

e
x
e
c
u
t
i
o
n

e
n
g
i
n
e

i
s

n
o
t

s
t
a
r
t
e
d

h
e
r
e

—

a

t
u
r
n

r
u
n
s

i
n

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
,

#

a
n
d

S
t
e
p
P
e
r
s
i
s
t
e
n
c
e

i
s

t
h
e

o
b
s
e
r
v
e
r

t
h
a
t

r
e
c
o
r
d
s

i
t
.

F
a
i
l
u
r
e
-
i
s
o
l
a
t
e
d

#

b
y

d
e
s
i
g
n
:

i
f

P
o
s
t
g
r
e
s

c
a
n
n
o
t

s
t
a
r
t
,

t
h
e

a
p
p

s
t
i
l
l

s
e
r
v
e
s

a
n
d

t
h
e

#

e
r
r
o
r

i
s

o
n
l
y

l
o
g
g
e
d
,

e
x
a
c
t
l
y

l
i
k
e

t
h
e

p
l
u
g
i
n

w
a
r
m
u
p

a
b
o
v
e
.

t
r
y
:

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
d
u
r
a
b
l
e
_
m
a
n
a
g
e
m
e
n
t

i
m
p
o
r
t

p
o
s
t
g
r
e
s

a
w
a
i
t

p
o
s
t
g
r
e
s
.
s
t
a
r
t
(
)

l
o
g
g
e
r
.
i
n
f
o
(
"
P
o
s
t
g
r
e
s

p
o
o
l

s
t
a
r
t
e
d
"
)

e
x
c
e
p
t

E
x
c
e
p
t
i
o
n

a
s

e
x
c
:

l
o
g
g
e
r
.
w
a
r
n
i
n
g
(
"
P
o
s
t
g
r
e
s

n
o
t

s
t
a
r
t
e
d
:

{
}
"
,

e
x
c
)

#

S
e
s
s
i
o
n
s

w
h
o
s
e

d
e
l
e
g
a
t
e
d

p
e
e
r

f
i
n
i
s
h
e
d

w
h
i
l
e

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

w
a
s

d
o
w
n

#

w
o
u
l
d

o
t
h
e
r
w
i
s
e

s
i
t

p
a
r
k
e
d

o
n

a

d
e
c
i
s
i
o
n

n
o
b
o
d
y

n
e
e
d
s

t
o

m
a
k
e
:

t
h
e

#

p
e
e
r
'
s

r
e
c
o
r
d
e
d

o
u
t
p
u
t

i
s

d
e
l
i
v
e
r
e
d

a
s

t
h
e

d
e
l
e
g
a
t
i
o
n
'
s

T
o
o
l
R
e
t
u
r
n

#

a
n
d

t
h
e

p
a
r
e
n
t

t
u
r
n

c
o
n
t
i
n
u
e
s

o
n

i
t
s

o
w
n
.

B
o
u
n
d
e
d

a
n
d

l
o
g
g
e
d
.

t
r
y
:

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
u
i
.
r
o
u
t
e
_
h
a
n
d
l
e
r
s
.
c
h
a
t

i
m
p
o
r
t

(

r
e
s
u
m
e
_
f
i
n
i
s
h
e
d
_
p
e
e
r
_
p
a
r
k
s
,

)

s
e
s
s
i
o
n
s

=

g
e
t
a
t
t
r
(
a
p
p
.
s
t
a
t
e
,

"
s
e
s
s
i
o
n
s
"
,

N
o
n
e
)

i
f

s
e
s
s
i
o
n
s

i
s

n
o
t

N
o
n
e
:

r
e
s
u
m
e
d

=

a
w
a
i
t

r
e
s
u
m
e
_
f
i
n
i
s
h
e
d
_
p
e
e
r
_
p
a
r
k
s
(
s
e
s
s
i
o
n
s
)

i
f

r
e
s
u
m
e
d
:

l
o
g
g
e
r
.
i
n
f
o
(

"
A
u
t
o
-
d
e
l
i
v
e
r
e
d

p
e
e
r

r
e
s
u
l
t
s

o
n

b
o
o
t

f
o
r

{
}

s
e
s
s
i
o
n
(
s
)
:

{
}
"
,

l
e
n
(
r
e
s
u
m
e
d
)
,

"
,

"
.
j
o
i
n
(
r
e
s
u
m
e
d
)
,

)

e
x
c
e
p
t

E
x
c
e
p
t
i
o
n

a
s

e
x
c
:

#

r
u
f
f
:

i
g
n
o
r
e
[
c
a
t
c
h
-
e
x
c
e
p
t
i
o
n
-
o
r
-
b
a
s
e
-
e
x
c
e
p
t
i
o
n
]

-

a

s
w
e
e
p

m
u
s
t

n
o
t

b
l
o
c
k

b
o
o
t

l
o
g
g
e
r
.
w
a
r
n
i
n
g
(
"
P
e
e
r

p
a
r
k

a
u
t
o
-
d
e
l
i
v
e
r
y

s
k
i
p
p
e
d
:

{
}
"
,

e
x
c
)

t
r
y
:

y
i
e
l
d

f
i
n
a
l
l
y
:

#

O
p
e
n

S
S
E

s
t
r
e
a
m
s

h
a
v
e

n
o

d
e
a
d
l
i
n
e

o
f

t
h
e
i
r

o
w
n
;

e
n
d

t
h
e
m

s
o

#

u
v
i
c
o
r
n
'
s

s
t
o
p

d
o
e
s

n
o
t

w
a
i
t

o
n

l
i
v
e

b
r
o
w
s
e
r

t
a
b
s
.

T
h
e

s
t
r
e
a
m

#

l
o
o
p
s

c
h
e
c
k

t
h
i
s

e
v
e
n
t

o
n

e
v
e
r
y

w
a
k
e

(
2
s
)

a
n
d

u
n
s
u
b
s
c
r
i
b
e
.

t
r
y
:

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
u
i

i
m
p
o
r
t

l
i
v
e
_
r
u
n

a
s

_
l
i
v
e
_
r
u
n

_
l
i
v
e
_
r
u
n
.
r
e
q
u
e
s
t
_
l
i
v
e
_
s
t
r
e
a
m
_
s
h
u
t
d
o
w
n
(
)

e
x
c
e
p
t

E
x
c
e
p
t
i
o
n

a
s

e
x
c
:

#

r
u
f
f
:

i
g
n
o
r
e
[
c
a
t
c
h
-
e
x
c
e
p
t
i
o
n
-
o
r
-
b
a
s
e
-
e
x
c
e
p
t
i
o
n
]

-

s
h
u
t
d
o
w
n

m
u
s
t

n
o
t

f
a
i
l

o
n

t
h
i
s

l
o
g
g
e
r
.
w
a
r
n
i
n
g
(
"
l
i
v
e
-
s
t
r
e
a
m

s
h
u
t
d
o
w
n

s
i
g
n
a
l

f
a
i
l
e
d
:

{
}
"
,

e
x
c
)

t
r
y
:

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
d
u
r
a
b
l
e
_
m
a
n
a
g
e
m
e
n
t

i
m
p
o
r
t

p
o
s
t
g
r
e
s

a
w
a
i
t

p
o
s
t
g
r
e
s
.
s
t
o
p
(
)

e
x
c
e
p
t

E
x
c
e
p
t
i
o
n

a
s

e
x
c
:

#

r
u
f
f
:

i
g
n
o
r
e
[
c
a
t
c
h
-
e
x
c
e
p
t
i
o
n
-
o
r
-
b
a
s
e
-
e
x
c
e
p
t
i
o
n
]

-

l
o
g
g
e
d

l
o
g
g
e
r
.
w
a
r
n
i
n
g
(
"
P
o
s
t
g
r
e
s

s
h
u
t
d
o
w
n
:

{
}
"
,

e
x
c
)

d
e
f

_
b
o
o
t
_
s
e
l
e
c
t
i
o
n
(

r
e
s
o
l
v
e
d
_
p
r
o
v
i
d
e
r
s
:

l
i
s
t
[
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
]
,

r
e
s
o
l
v
e
d
_
m
o
d
e
l
:

s
t
r
,

r
o
o
t
_
d
i
r
:

s
t
r

)

-
>

t
u
p
l
e
[
d
i
c
t
[
s
t
r
,

s
t
r
]
,

s
t
r

|

N
o
n
e
]
:

"
"
"
T
h
e

a
g
e
n
t
-
>
m
o
d
e
l

d
e
f
a
u
l
t
s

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
t
a
r
t
s

w
i
t
h
.

T
h
e

u
s
e
r
'
s

p
e
r
s
i
s
t
e
d

c
h
o
i
c
e
s

w
i
n

o
v
e
r

t
h
e

c
o
n
f
i
g
u
r
a
t
i
o
n
'
s

d
e
f
a
u
l
t
s
,

s
o

a

r
e
s
t
a
r
t

d
o
e
s

n
o
t

r
e
s
e
t

t
h
e

c
h
a
t

s
u
r
f
a
c
e
'
s

p
i
c
k
e
r
s
.

A

m
o
d
e
l

t
h
e

c
o
n
f
i
g
u
r
a
t
i
o
n

n
o

l
o
n
g
e
r

l
i
s
t
s

i
s

d
r
o
p
p
e
d

r
a
t
h
e
r

t
h
a
n

h
o
n
o
r
e
d
,

a
n
d

a
n

a
g
e
n
t

t
h
e

r
e
g
i
s
t
r
y

n
o

l
o
n
g
e
r

h
a
s

l
i
k
e
w
i
s
e

—

a

s
t
a
l
e

c
h
o
i
c
e

m
u
s
t

n
e
v
e
r

m
a
k
e

t
h
e

f
i
r
s
t

t
u
r
n

f
a
i
l
.

:
p
a
r
a
m

r
e
s
o
l
v
e
d
_
p
r
o
v
i
d
e
r
s
:

T
h
e

p
r
o
v
i
d
e
r
/
m
o
d
e
l

p
a
i
r
s

t
h
i
s

a
p
p

s
e
r
v
e
s
.

:
p
a
r
a
m

r
e
s
o
l
v
e
d
_
m
o
d
e
l
:

T
h
e

c
o
n
f
i
g
u
r
a
t
i
o
n
'
s

d
e
f
a
u
l
t

m
o
d
e
l
.

:
p
a
r
a
m

r
o
o
t
_
d
i
r
:

W
o
r
k
s
p
a
c
e

r
o
o
t

t
h
e

s
e
l
e
c
t
i
o
n

b
e
l
o
n
g
s

t
o
.

:
r
e
t
u
r
n
:

`
`
(
a
g
e
n
t
_
m
o
d
e
l
s
,

a
c
t
i
v
e
_
a
g
e
n
t
)
`
`

—

t
h
e

m
a
p
'
s

`
`
c
h
a
t
`
`

r
o
w

f
a
l
l
s

b
a
c
k

t
o

t
h
e

c
o
n
f
i
g
u
r
e
d

d
e
f
a
u
l
t
,

a
n
d

t
h
e

a
g
e
n
t

i
s

`
`
N
o
n
e
`
`

f
o
r

t
h
e

d
e
f
a
u
l
t

c
h
a
t

a
g
e
n
t
.

"
"
"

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
u
i
.
s
e
l
e
c
t
i
o
n

i
m
p
o
r
t

r
e
a
d
_
a
c
t
i
v
e
_
a
g
e
n
t
,

r
e
a
d
_
s
e
l
e
c
t
i
o
n

s
e
l
e
c
t
i
o
n

=

r
e
a
d
_
s
e
l
e
c
t
i
o
n
(
r
o
o
t
_
d
i
r
)

k
n
o
w
n
_
m
o
d
e
l
s

=

{
s
t
r
(
i
t
e
m
.
g
e
t
(
"
m
o
d
e
l
"
)

o
r

"
"
)

f
o
r

i
t
e
m

i
n

r
e
s
o
l
v
e
d
_
p
r
o
v
i
d
e
r
s
}

a
g
e
n
t
_
m
o
d
e
l
s

=

{

a
g
e
n
t
:

m
o
d
e
l

f
o
r

a
g
e
n
t
,

m
o
d
e
l

i
n

s
e
l
e
c
t
i
o
n
.
i
t
e
m
s
(
)

i
f

m
o
d
e
l

a
n
d

(
n
o
t

k
n
o
w
n
_
m
o
d
e
l
s

o
r

m
o
d
e
l

i
n

k
n
o
w
n
_
m
o
d
e
l
s
)

}

#

T
h
e

c
h
a
t

a
g
e
n
t

i
s

t
h
e

s
e
s
s
i
o
n
'
s

b
r
a
i
n
,

s
o

i
t
s

r
o
w

a
l
w
a
y
s

h
a
s

a
n

#

a
n
s
w
e
r
:

t
h
e

u
s
e
r
'
s

c
h
o
i
c
e
,

e
l
s
e

t
h
e

c
o
n
f
i
g
u
r
e
d

d
e
f
a
u
l
t
.

a
g
e
n
t
_
m
o
d
e
l
s
.
s
e
t
d
e
f
a
u
l
t
(
D
E
F
A
U
L
T
_
A
G
E
N
T
,

r
e
s
o
l
v
e
d
_
m
o
d
e
l
)

r
e
t
u
r
n

(
a
g
e
n
t
_
m
o
d
e
l
s
,

r
e
a
d
_
a
c
t
i
v
e
_
a
g
e
n
t
(
r
o
o
t
_
d
i
r
)
)

d
e
f

c
r
e
a
t
e
_
a
p
p
(

h
a
r
n
e
s
s
:

H
a
r
n
e
s
s

|

N
o
n
e

=

N
o
n
e
,

*
,

p
r
o
v
i
d
e
r
s
:

l
i
s
t
[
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
]

|

N
o
n
e

=

N
o
n
e
,

a
c
t
i
v
e
_
p
r
o
v
i
d
e
r
:

s
t
r

|

N
o
n
e

=

N
o
n
e
,

w
e
b
_
p
o
r
t
:

i
n
t

=

8
0
0
1
,

)

-
>

F
a
s
t
A
P
I
:

"
"
"
C
r
e
a
t
e

t
h
e

B
e
r
g
A
g
e
n
t
s

F
a
s
t
A
P
I

a
p
p
l
i
c
a
t
i
o
n
.

:
p
a
r
a
m

h
a
r
n
e
s
s
:

S
h
a
r
e
d

h
a
r
n
e
s
s
;

a

d
e
f
a
u
l
t

o
n
e

i
s

b
u
i
l
t

w
h
e
n

N
o
n
e

s
o

t
h
e

a
p
p

a
l
s
o

w
o
r
k
s

s
t
a
n
d
a
l
o
n
e
.

:
p
a
r
a
m

p
r
o
v
i
d
e
r
s
:

P
r
o
v
i
d
e
r
/
m
o
d
e
l

p
a
i
r
s
;

r
e
s
o
l
v
e
d

f
r
o
m

s
e
t
t
i
n
g
s

w
h
e
n

N
o
n
e
.

:
p
a
r
a
m

a
c
t
i
v
e
_
p
r
o
v
i
d
e
r
:

A
c
t
i
v
e

p
r
o
v
i
d
e
r

o
v
e
r
r
i
d
e
.

:
p
a
r
a
m

w
e
b
_
p
o
r
t
:

T
h
e

p
o
r
t

t
h
i
s

a
p
p

w
i
l
l

s
e
r
v
e

o
n
,

f
r
o
m

`
`
-
-
p
o
r
t
`
`
.

F
o
r
w
a
r
d
e
d

t
o

t
h
e

A
2
A

s
u
r
f
a
c
e

s
o

a

p
e
e
r
'
s

c
a
l
l
b
a
c
k

U
R
L

p
o
i
n
t
s

b
a
c
k

a
t

t
h
e

p
o
r
t

b
e
r
g

i
s

a
c
t
u
a
l
l
y

o
n
.

:
r
e
t
u
r
n
:

C
o
n
f
i
g
u
r
e
d

F
a
s
t
A
P
I

a
p
p
l
i
c
a
t
i
o
n
.

"
"
"

s
e
t
t
i
n
g
s

=

g
e
t
_
s
e
t
t
i
n
g
s
(
)

#

T
H
E

O
N
E

r
e
g
i
s
t
r
y
.

T
h
i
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

i
t
s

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
`
`

w
h
e
n

n
o
n
e

w
a
s

#

p
a
s
s
e
d
,

s
o

t
h
e

a
p
p

h
e
l
d

o
n
e

a
g
e
n
t

l
i
s
t

w
h
i
l
e

t
h
e

c
h
a
t

p
a
t
h

r
e
a
d

#

a
n
o
t
h
e
r
:

`
`
r
e
g
i
s
t
e
r
_
s
p
e
c
_
a
g
e
n
t
s
`
`

l
a
n
d
e
d

a

u
s
e
r
'
s

a
g
e
n
t

i
n

T
H
I
S

#

o
b
j
e
c
t

w
h
i
l
e

`
`
_
b
u
i
l
d
_
t
u
r
n
_
a
g
e
n
t
`
`

r
e
a
d

`
`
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
`
`
,

a
n
d

#

t
h
e

c
h
a
t

e
n
d
p
o
i
n
t

a
n
s
w
e
r
e
d

`
`
K
e
y
E
r
r
o
r
:

U
n
k
n
o
w
n

a
g
e
n
t
`
`

f
o
r

a
n

a
g
e
n
t

#

t
h
e

U
I

w
a
s

o
f
f
e
r
i
n
g
.

`
`
r
e
g
i
s
t
r
y
.
p
y
`
`
'
s

d
o
c
s
t
r
i
n
g

a
l
r
e
a
d
y

n
a
m
e
s

t
h
i
s

#

e
x
a
c
t

f
a
i
l
u
r
e

(
"
o
n
e

a
p
p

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
"
)
;

t
h
i
s

c
a
l
l

s
i
t
e

#

r
e
i
n
t
r
o
d
u
c
e
d

i
t
.

r
e
s
o
l
v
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

=

h
a
r
n
e
s
s

o
r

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

r
e
s
o
l
v
e
d
_
p
r
o
v
i
d
e
r

=

a
c
t
i
v
e
_
p
r
o
v
i
d
e
r

o
r

s
e
t
t
i
n
g
s
.
p
r
o
v
i
d
e
r

#

D
e
f
a
u
l
t

m
o
d
e
l
:

t
h
e

o
n
e

r
u
l
e
,

t
h
e

s
a
m
e

o
n
e

e
v
e
r
y

c
h
a
t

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

#

t
h
e

u
n
n
a
m
e
d

c
a
s
e

w
i
t
h

(
`
`
r
e
s
o
l
v
e
_
d
e
f
a
u
l
t
_
m
o
d
e
l
`
`
)
.

T
h
e

c
o
n
f
i
g
u
r
e
d

#

d
e
f
a
u
l
t

w
i
n
s

w
h
e
n

i
t

n
a
m
e
s

a

d
e
c
l
a
r
e
d

m
o
d
e
l

-

i
t

m
a
y

l
i
v
e

u
n
d
e
r

a

#

d
i
f
f
e
r
e
n
t

p
r
o
v
i
d
e
r

b
l
o
c
k
,

a
n
d

t
h
e

p
r
o
v
i
d
e
r

f
o
l
l
o
w
s

t
h
e

m
o
d
e
l

-

#

o
t
h
e
r
w
i
s
e

t
h
e

f
i
r
s
t

m
o
d
e
l

u
n
d
e
r

t
h
e

a
c
t
i
n
g

p
r
o
v
i
d
e
r

i
s

u
s
e
d
.

#

B
o
o
t

a
n
d

a

t
u
r
n

t
h
e
r
e
f
o
r
e

a
l
w
a
y
s

a
g
r
e
e

o
n

w
h
a
t

a
n

u
n
n
a
m
e
d

r
u
n

i
s
.

r
e
s
o
l
v
e
d

=

r
e
s
o
l
v
e
_
d
e
f
a
u
l
t
_
m
o
d
e
l
(
p
r
o
v
i
d
e
r
=
r
e
s
o
l
v
e
d
_
p
r
o
v
i
d
e
r
)

r
e
s
o
l
v
e
d
_
m
o
d
e
l

=

r
e
s
o
l
v
e
d
[
"
m
o
d
e
l
"
]

r
e
s
o
l
v
e
d
_
p
r
o
v
i
d
e
r

=

r
e
s
o
l
v
e
d
[
"
p
r
o
v
i
d
e
r
"
]

o
r

r
e
s
o
l
v
e
d
_
p
r
o
v
i
d
e
r

#

P
r
o
v
i
d
e
r

l
i
s
t
:

e
x
p
l
i
c
i
t

o
v
e
r
r
i
d
e

w
i
n
s
,

e
l
s
e

e
v
e
r
y

r
e
g
i
s
t
r
y

p
a
i
r
.

i
f

p
r
o
v
i
d
e
r
s

i
s

n
o
t

N
o
n
e
:

r
e
s
o
l
v
e
d
_
p
r
o
v
i
d
e
r
s

=

p
r
o
v
i
d
e
r
s

e
l
i
f

s
e
t
t
i
n
g
s
.
p
r
o
v
i
d
e
r
_
l
i
s
t
:

r
e
s
o
l
v
e
d
_
p
r
o
v
i
d
e
r
s

=

[

{
"
n
a
m
e
"
:

i
t
e
m
.
g
e
t
(
"
n
a
m
e
"
,

"
"
)
,

"
m
o
d
e
l
"
:

i
t
e
m
.
g
e
t
(
"
m
o
d
e
l
"
,

"
"
)
}

f
o
r

i
t
e
m

i
n

s
e
t
t
i
n
g
s
.
p
r
o
v
i
d
e
r
_
l
i
s
t

]

e
l
s
e
:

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
p
r
o
v
i
d
e
r
s
.
r
e
g
i
s
t
r
y

i
m
p
o
r
t

l
i
s
t
_
m
o
d
e
l
s

p
a
i
r
s

=

l
i
s
t
_
m
o
d
e
l
s
(
s
e
t
t
i
n
g
s
.
m
o
d
e
l
_
d
u
m
p
(
)
)

r
e
s
o
l
v
e
d
_
p
r
o
v
i
d
e
r
s

=

(

[
{
"
n
a
m
e
"
:

m
[
"
p
r
o
v
i
d
e
r
"
]
,

"
m
o
d
e
l
"
:

m
[
"
m
o
d
e
l
"
]
}

f
o
r

m

i
n

p
a
i
r
s
]

i
f

p
a
i
r
s

e
l
s
e

[
{
"
n
a
m
e
"
:

r
e
s
o
l
v
e
d
_
p
r
o
v
i
d
e
r
,

"
m
o
d
e
l
"
:

r
e
s
o
l
v
e
d
_
m
o
d
e
l
}
]

)

#

T
h
e

u
s
e
r
'
s

l
a
s
t

a
g
e
n
t

a
n
d

m
o
d
e
l

c
h
o
i
c
e
s

o
u
t
l
i
v
e

t
h
e

p
r
o
c
e
s
s
:

a

#

r
e
s
t
a
r
t
,

a

r
e
l
o
a
d

o
r

a

f
r
e
s
h

w
i
n
d
o
w

s
t
a
r
t
s

f
r
o
m

t
h
e
m

r
a
t
h
e
r

t
h
a
n

#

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
f
i
g
u
r
a
t
i
o
n
'
s

d
e
f
a
u
l
t
s
.

a
g
e
n
t
_
m
o
d
e
l
s
,

a
c
t
i
v
e
_
a
g
e
n
t

=

_
b
o
o
t
_
s
e
l
e
c
t
i
o
n
(

r
e
s
o
l
v
e
d
_
p
r
o
v
i
d
e
r
s
,

r
e
s
o
l
v
e
d
_
m
o
d
e
l
,

s
e
t
t
i
n
g
s
.
r
o
o
t
_
d
i
r

)

s
e
s
s
i
o
n
s

=

S
e
s
s
i
o
n
M
a
n
a
g
e
r
(

a
c
t
i
v
e
_
p
r
o
v
i
d
e
r
=
r
e
s
o
l
v
e
d
_
p
r
o
v
i
d
e
r
,

a
g
e
n
t
_
m
o
d
e
l
s
=
a
g
e
n
t
_
m
o
d
e
l
s
,

a
c
t
i
v
e
_
a
g
e
n
t
=
a
c
t
i
v
e
_
a
g
e
n
t
,

r
o
o
t
_
d
i
r
=
s
e
t
t
i
n
g
s
.
r
o
o
t
_
d
i
r
,

)

a
p
p

=

F
a
s
t
A
P
I
(
t
i
t
l
e
=
"
B
e
r
g
A
g
e
n
t
s
"
,

l
i
f
e
s
p
a
n
=
_
l
i
f
e
s
p
a
n
)

#

K
e
e
p

b
r
o
w
s
e
r
s

f
r
o
m

r
u
n
n
i
n
g

s
t
a
l
e

f
r
o
n
t
e
n
d

v
i
n
t
a
g
e
s
.

H
T
M
L

d
o
c
u
m
e
n
t
s

#

a
r
e

e
n
t
r
y

p
o
i
n
t
s

(
t
h
e
y

r
e
f
e
r
e
n
c
e

h
a
s
h
e
d

J
S
/
C
S
S
)
,

s
o

t
h
e
y

m
u
s
t

#

r
e
v
a
l
i
d
a
t
e

e
v
e
r
y

l
o
a
d
;

t
h
e

h
a
s
h
e
d

a
s
s
e
t
s

u
n
d
e
r

/
_
n
e
x
t
/
s
t
a
t
i
c

s
t
a
y

#

l
o
n
g
-
c
a
c
h
e
d
.

W
i
t
h
o
u
t

t
h
i
s
,

o
n
e

t
a
b

c
a
n

r
u
n

l
a
s
t

w
e
e
k
'
s

A
p
p

n
e
x
t

#

t
o

a

f
r
e
s
h

p
a
g
e

(
o
b
s
e
r
v
e
d
:

o
l
d

c
h
a
t

U
I

b
e
s
i
d
e

t
h
e

n
e
w

h
i
s
t
o
r
y

#

p
a
g
e

o
n

t
h
e

s
a
m
e

o
r
i
g
i
n
)
.

P
l
u
g
i
n

U
I

b
u
n
d
l
e
s

g
e
t

t
h
e

s
a
m
e

#

t
r
e
a
t
m
e
n
t

f
o
r

a

d
i
f
f
e
r
e
n
t

r
e
a
s
o
n
:

t
h
e
i
r

U
R
L

n
e
v
e
r

c
h
a
n
g
e
s
,

b
u
t

#

t
h
e

p
l
u
g
i
n

c
a
n

r
e
b
u
i
l
d

t
h
e

b
u
n
d
l
e

a
t

a
n
y

t
i
m
e
,

s
o

a

c
a
c
h
e
d

c
o
p
y

#

s
i
l
e
n
t
l
y

h
i
d
e
s

p
l
u
g
i
n

w
o
r
k

(
o
b
s
e
r
v
e
d
:

s
t
a
l
e

s
u
b
t
a
s
k

U
I

s
e
r
v
e
d

#

a
f
t
e
r

a

r
e
b
u
i
l
d
)
.

R
e
v
a
l
i
d
a
t
e
,

n
o
t

n
o
-
s
t
o
r
e

—

t
h
e

e
t
a
g

s
t
i
l
l

#

m
a
k
e
s

t
h
i
s

c
h
e
a
p
.

#

#

P
u
r
e

A
S
G
I
,

d
e
l
i
b
e
r
a
t
e
l
y

n
o
t

`
`
@
a
p
p
.
m
i
d
d
l
e
w
a
r
e
(
"
h
t
t
p
"
)
`
`
:

#

B
a
s
e
H
T
T
P
M
i
d
d
l
e
w
a
r
e

b
u
f
f
e
r
s

e
v
e
r
y

r
e
s
p
o
n
s
e

t
h
r
o
u
g
h

a

m
e
m
o
r
y

#

s
t
r
e
a
m
,

w
h
i
c
h

t
u
r
n
s

e
a
c
h

S
S
E

s
t
r
e
a
m

i
n
t
o

a

t
a
s
k

t
h
a
t

u
v
i
c
o
r
n
'
s

#

s
h
u
t
d
o
w
n

c
a
n
c
e
l
s

m
i
d
-
r
e
c
e
i
v
e

—

a
n

A
S
G
I

e
x
c
e
p
t
i
o
n

i
n

t
h
e

l
o
g

o
n

#

e
v
e
r
y

r
e
s
t
a
r
t
.

T
h
i
s

w
r
a
p
p
e
r

o
n
l
y

t
o
u
c
h
e
s

r
e
s
p
o
n
s
e
-
s
t
a
r
t

h
e
a
d
e
r
s
.

c
l
a
s
s

_
N
o
C
a
c
h
e
D
o
c
u
m
e
n
t
s
M
i
d
d
l
e
w
a
r
e
:

"
"
"
S
e
t

`
`
C
a
c
h
e
-
C
o
n
t
r
o
l
:

n
o
-
c
a
c
h
e
`
`

o
n

d
o
c
u
m
e
n
t

r
e
s
p
o
n
s
e
s
.
"
"
"

d
e
f

_
_
i
n
i
t
_
_
(
s
e
l
f
,

a
s
g
i
_
a
p
p
:

A
n
y
)

-
>

N
o
n
e
:

"
"
"
W
r
a
p

o
n
e

A
S
G
I

a
p
p
.

:
p
a
r
a
m

a
s
g
i
_
a
p
p
:

T
h
e

a
p
p

i
n
s
i
d
e

t
h
i
s

m
i
d
d
l
e
w
a
r
e
.

"
"
"

s
e
l
f
.
_
a
p
p

=

a
s
g
i
_
a
p
p

a
s
y
n
c

d
e
f

_
_
c
a
l
l
_
_
(
s
e
l
f
,

s
c
o
p
e
:

A
n
y
,

r
e
c
e
i
v
e
:

A
n
y
,

s
e
n
d
:

A
n
y
)

-
>

N
o
n
e
:

"
"
"
R
e
w
r
i
t
e

t
h
e

c
a
c
h
e

h
e
a
d
e
r

o
n

d
o
c
u
m
e
n
t

r
e
s
p
o
n
s
e
s
.

:
p
a
r
a
m

s
c
o
p
e
:

A
S
G
I

s
c
o
p
e
.

:
p
a
r
a
m

r
e
c
e
i
v
e
:

A
S
G
I

r
e
c
e
i
v
e

c
a
l
l
a
b
l
e
.

:
p
a
r
a
m

s
e
n
d
:

A
S
G
I

s
e
n
d

c
a
l
l
a
b
l
e
.

"
"
"

i
f

s
c
o
p
e
[
"
t
y
p
e
"
]

!
=

"
h
t
t
p
"
:

a
w
a
i
t

s
e
l
f
.
_
a
p
p
(
s
c
o
p
e
,

r
e
c
e
i
v
e
,

s
e
n
d
)

r
e
t
u
r
n

p
a
t
h

=

s
t
r
(
s
c
o
p
e
.
g
e
t
(
"
p
a
t
h
"
)

o
r

"
"
)

a
s
y
n
c

d
e
f

_
s
e
n
d
(
m
e
s
s
a
g
e
:

A
n
y
)

-
>

N
o
n
e
:

"
"
"
A
d
d

t
h
e

h
e
a
d
e
r

w
h
e
r
e

t
h
e

r
e
s
p
o
n
s
e

i
s

a

d
o
c
u
m
e
n
t
.

:
p
a
r
a
m

m
e
s
s
a
g
e
:

O
n
e

A
S
G
I

m
e
s
s
a
g
e

o
n

i
t
s

w
a
y

o
u
t
.

"
"
"

i
f

m
e
s
s
a
g
e
[

"
t
y
p
e
"

]

=
=

"
h
t
t
p
.
r
e
s
p
o
n
s
e
.
s
t
a
r
t
"

a
n
d

n
o
t

p
a
t
h
.
s
t
a
r
t
s
w
i
t
h
(
"
/
a
p
i
"
)
:

h
e
a
d
e
r
s

=

l
i
s
t
(
m
e
s
s
a
g
e
.
g
e
t
(
"
h
e
a
d
e
r
s
"
)

o
r

[
]
)

c
o
n
t
e
n
t
_
t
y
p
e

=

b
"
"

f
o
r

n
a
m
e
,

v
a
l
u
e

i
n

h
e
a
d
e
r
s
:

i
f

n
a
m
e
.
l
o
w
e
r
(
)

=
=

b
"
c
o
n
t
e
n
t
-
t
y
p
e
"
:

c
o
n
t
e
n
t
_
t
y
p
e

=

v
a
l
u
e
.
l
o
w
e
r
(
)

b
r
e
a
k

i
f

b
"
t
e
x
t
/
h
t
m
l
"

i
n

c
o
n
t
e
n
t
_
t
y
p
e

o
r

p
a
t
h
.
s
t
a
r
t
s
w
i
t
h
(

"
/
b
e
r
g
-
p
l
u
g
i
n
s
/
"

)
:

h
e
a
d
e
r
s

=

[

(
n
a
m
e
,

v
a
l
u
e
)

f
o
r

n
a
m
e
,

v
a
l
u
e

i
n

h
e
a
d
e
r
s

i
f

n
a
m
e
.
l
o
w
e
r
(
)

!
=

b
"
c
a
c
h
e
-
c
o
n
t
r
o
l
"

]

h
e
a
d
e
r
s
.
a
p
p
e
n
d
(
(
b
"
c
a
c
h
e
-
c
o
n
t
r
o
l
"
,

b
"
n
o
-
c
a
c
h
e
"
)
)

m
e
s
s
a
g
e
[
"
h
e
a
d
e
r
s
"
]

=

h
e
a
d
e
r
s

a
w
a
i
t

s
e
n
d
(
m
e
s
s
a
g
e
)

a
w
a
i
t

s
e
l
f
.
_
a
p
p
(
s
c
o
p
e
,

r
e
c
e
i
v
e
,

_
s
e
n
d
)

a
p
p
.
a
d
d
_
m
i
d
d
l
e
w
a
r
e
(
_
N
o
C
a
c
h
e
D
o
c
u
m
e
n
t
s
M
i
d
d
l
e
w
a
r
e
)

#

L
o
c
a
l

d
e
v

C
O
R
S
:

`
n
e
x
t

d
e
v
`

(
a
n
y

l
o
c
a
l
h
o
s
t

p
o
r
t
)

t
a
l
k
s

t
o

t
h
i
s

#

b
a
c
k
e
n
d

d
i
r
e
c
t
l
y

w
h
e
n

N
E
X
T
_
P
U
B
L
I
C
_
A
P
I
_
B
A
S
E
_
U
R
L

i
s

s
e
t
.

#

P
r
o
d
u
c
t
i
o
n

s
e
r
v
e
s

t
h
e

s
t
a
t
i
c

e
x
p
o
r
t

s
a
m
e
-
o
r
i
g
i
n
,

s
o

t
h
i
s

i
s

#

a

n
o
-
o
p

t
h
e
r
e
.

a
p
p
.
a
d
d
_
m
i
d
d
l
e
w
a
r
e
(

C
O
R
S
M
i
d
d
l
e
w
a
r
e
,

a
l
l
o
w
_
o
r
i
g
i
n
_
r
e
g
e
x
=
r
"
h
t
t
p
:
/
/
(
l
o
c
a
l
h
o
s
t
|
1
2
7
\
.
0
\
.
0
\
.
1
)
:
\
d
+
"
,

a
l
l
o
w
_
m
e
t
h
o
d
s
=
[
"
*
"
]
,

a
l
l
o
w
_
h
e
a
d
e
r
s
=
[
"
*
"
]
,

)

a
p
p
.
s
t
a
t
e
.
h
a
r
n
e
s
s

=

r
e
s
o
l
v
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

a
p
p
.
s
t
a
t
e
.
s
e
s
s
i
o
n
s

=

s
e
s
s
i
o
n
s

r
o
u
t
e
r

=

c
r
e
a
t
e
_
r
o
u
t
e
r
(

r
e
s
o
l
v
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
,

s
e
s
s
i
o
n
s
,

p
r
o
v
i
d
e
r
s
=
r
e
s
o
l
v
e
d
_
p
r
o
v
i
d
e
r
s
,

w
e
b
_
p
o
r
t
=
w
e
b
_
p
o
r
t
,

)

a
p
p
.
i
n
c
l
u
d
e
_
r
o
u
t
e
r
(
r
o
u
t
e
r
)

#

B
e
r
g
'
s

a
g
e
n
t
s

a
r
e

p
e
e
r
s

o
v
e
r

A
2
A
:

e
a
c
h

r
e
g
i
s
t
r
y

e
n
t
r
y

g
e
t
s

a

c
a
r
d

a
n
d

a

#

J
S
O
N
-
R
P
C

e
n
d
p
o
i
n
t

u
n
d
e
r

/
a
2
a
/
<
n
a
m
e
>
.

M
o
u
n
t
e
d

h
e
r
e
,

a
f
t
e
r

t
h
e

r
o
u
t
e
r
,

#

b
e
c
a
u
s
e

t
h
e

p
r
o
t
o
c
o
l

i
s

a

s
e
c
o
n
d

f
r
o
n
t

d
o
o
r

o
n
t
o

t
h
e

s
a
m
e

a
g
e
n
t

r
e
g
i
s
t
r
y

#

—

n
o
t

a

r
o
u
t
e

h
a
n
d
l
e
r

i
n
s
i
d
e

t
h
e

w
e
b
a
p
p
'
s

o
w
n

A
P
I
.

t
r
y
:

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
a
2
a
_
s
u
r
f
a
c
e
.
s
e
r
v
e

i
m
p
o
r
t

s
e
r
v
e
_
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

s
e
r
v
e
_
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
(

a
p
p
,

h
a
r
n
e
s
s
=
a
p
p
.
s
t
a
t
e
.
h
a
r
n
e
s
s
,

b
a
s
e
_
u
r
l
=
f
"
h
t
t
p
:
/
/
1
2
7
.
0
.
0
.
1
:
{
w
e
b
_
p
o
r
t
}
"
,

)

e
x
c
e
p
t

E
x
c
e
p
t
i
o
n

a
s

e
x
c
:

#

r
u
f
f
:

i
g
n
o
r
e
[
c
a
t
c
h
-
e
x
c
e
p
t
i
o
n
-
o
r
-
b
a
s
e
-
e
x
c
e
p
t
i
o
n
]

-

a

p
r
o
t
o
c
o
l

m
u
s
t

n
o
t

s
t
o
p

t
h
e

a
p
p

#

F
a
i
l
u
r
e
-
i
s
o
l
a
t
e
d

l
i
k
e

t
h
e

p
l
u
g
i
n

w
a
r
m
u
p

a
b
o
v
e
:

t
h
e

w
e
b

U
I

a
n
d

c
h
a
t

#

k
e
e
p

s
e
r
v
i
n
g

e
v
e
n

i
f

t
h
e

A
2
A

s
u
r
f
a
c
e

c
a
n
n
o
t

s
t
a
r
t
.

l
o
g
g
e
r
.
w
a
r
n
i
n
g
(
"
A
2
A

a
g
e
n
t

s
u
r
f
a
c
e

n
o
t

m
o
u
n
t
e
d
:

{
}
"
,

e
x
c
)

@
a
p
p
.
g
e
t
(
"
/
a
p
i
/
h
e
a
l
t
h
"
)

a
s
y
n
c

d
e
f

h
e
a
l
t
h
(
)

-
>

d
i
c
t
[
s
t
r
,

s
t
r
]
:

"
"
"
L
i
v
e
n
e
s
s

p
r
o
b
e
.
"
"
"

r
e
t
u
r
n

{
"
s
t
a
t
u
s
"
:

"
o
k
"
}

#

P
l
u
g
i
n

U
I

a
s
s
e
t
s

m
u
s
t

b
e

m
o
u
n
t
e
d

B
E
F
O
R
E

t
h
e

"
/
"

c
a
t
c
h
-
a
l
l

b
e
l
o
w
:

#

S
t
a
r
l
e
t
t
e

m
a
t
c
h
e
s

m
o
u
n
t
s

i
n

r
e
g
i
s
t
r
a
t
i
o
n

o
r
d
e
r
,

s
o

a

l
a
t
e
r

"
/
"

#

w
o
u
l
d

s
w
a
l
l
o
w

/
b
e
r
g
-
p
l
u
g
i
n
s
/
*

a
n
d

l
o
o
k

f
o
r

i
t

i
n
s
i
d
e

t
h
e

w
e
b
a
p
p

#

d
i
s
t

(
o
b
s
e
r
v
e
d

a
s

a

4
0
4

f
o
r

a

b
u
n
d
l
e

t
h
a
t

e
x
i
s
t
s

o
n

d
i
s
k
)
.

_
r
e
g
i
s
t
e
r
_
p
l
u
g
i
n
_
a
s
s
e
t
_
r
o
u
t
e
(
a
p
p
)

#

T
h
e

U
I

i
s

s
e
r
v
e
d

b
y

i
t
s

o
w
n

N
e
x
t

s
e
r
v
e
r

(
t
h
e

d
e
v

t
a
r
g
e
t

r
u
n
s

i
t

b
e
s
i
d
e

#

t
h
i
s

A
P
I

o
n

:
3
1
0
0
)
,

n
e
v
e
r

b
y

t
h
i
s

o
r
i
g
i
n
:

`
o
u
t
p
u
t
:

"
e
x
p
o
r
t
"
`

i
s

g
o
n
e

#

f
r
o
m

n
e
x
t
.
c
o
n
f
i
g
.
m
j
s
,

a
n
d

a

r
e
a
l

N
e
x
t

s
e
r
v
e
r

h
o
s
t
s

i
t
s

o
w
n

r
o
u
t
e
s
.

#

L
o
g
g
e
d

a
t

i
n
f
o

-

a

w
a
r
n
i
n
g

h
e
r
e

r
e
a
d
s

l
i
k
e

a

b
r
o
k
e
n

i
n
s
t
a
l
l

w
h
e
n

#

n
o
t
h
i
n
g

i
s

w
r
o
n
g
.

l
o
g
g
e
r
.
i
n
f
o
(

"
T
h
e

w
e
b

U
I

i
s

s
e
r
v
e
d

b
y

i
t
s

o
w
n

N
e
x
t

s
e
r
v
e
r

(
d
e
f
a
u
l
t

"

"
h
t
t
p
:
/
/
l
o
c
a
l
h
o
s
t
:
3
1
0
0
)
,

n
o
t

b
y

t
h
i
s

A
P
I
.
"

)

r
e
t
u
r
n

a
p
p

