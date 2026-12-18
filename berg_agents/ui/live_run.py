
"
"
"
L
i
v
e

t
u
r
n
s
:

o
n
e

r
u
n

p
e
r

s
e
s
s
i
o
n
,

r
u
n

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

s
t
r
e
a
m
e
d

a
s

i
t

h
a
p
p
e
n
s
.

T
h
e

r
u
n

i
s

t
h
e

r
e
q
u
e
s
t

—

`
`
a
g
e
n
t
.
r
u
n
(
.
.
.
)
`
`

o
n

t
h
e

e
v
e
n
t

l
o
o
p
,

i
t
s

n
a
t
i
v
e

e
v
e
n
t
s

p
u
s
h
e
d

t
o

a

q
u
e
u
e

t
h
e

S
S
E

e
n
c
o
d
e
r

r
e
a
d
s
.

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

r
i
d
e
s

a
l
o
n
g

a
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

(
s
n
a
p
s
h
o
t
s
,

s
t
e
p

t
r
a
i
l
,

t
o
o
l
-
e
f
f
e
c
t

l
e
d
g
e
r
)

a
n
d

t
h
e

C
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
S
t
o
r
e

c
a
r
r
i
e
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
,

s
o

a

r
e
l
o
a
d

r
e
b
u
i
l
d
s

t
h
e

s
a
m
e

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

a
n
d

a

c
r
a
s
h

m
i
d
-
t
u
r
n

l
e
a
v
e
s

a

r
e
s
u
m
a
b
l
e

s
n
a
p
s
h
o
t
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

i
m
p
o
r
t

O
r
d
e
r
e
d
D
i
c
t

i
m
p
o
r
t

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

j
s
o
n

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
:

O
n
e

e
n
t
r
y

p
e
r

s
e
s
s
i
o
n

w
i
t
h

a

r
u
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

o
w
n
s
.

A

r
u
n

l
i
v
e
s

h
e
r
e

#
:

o
n
l
y

w
h
i
l
e

i
t

c
a
n

b
e

p
u
s
h
e
d
,

s
t
e
e
r
e
d
,

a
p
p
r
o
v
e
d

o
r

r
e
s
u
m
e
d

-

t
h
a
t

i
s
,

#
:

w
h
i
l
e

i
t

i
s

r
u
n
n
i
n
g

o
r

p
a
r
k
e
d

o
n

a

g
a
t
e
.

T
e
r
m
i
n
a
l

r
u
n
s

a
r
e

r
e
l
e
a
s
e
d

#
:

(
s
e
e

`
`
L
i
v
e
R
u
n
.
_
s
e
t
t
l
e
`
`
)
,

b
e
c
a
u
s
e

a

f
i
n
i
s
h
e
d

t
u
r
n

n
e
e
d
s

n
o
t
h
i
n
g

h
e
r
e

#
:

t
h
a
t

i
t
s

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

r
e
c
o
r
d

d
o
e
s

n
o
t

a
l
r
e
a
d
y

h
o
l
d
.

_
r
u
n
s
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

L
i
v
e
R
u
n
]

=

{
}

#
:

S
u
b
s
c
r
i
b
e
r
s

t
o

t
h
e

s
e
t

o
f

s
e
s
s
i
o
n
s

t
h
a
t

c
u
r
r
e
n
t
l
y

h
a
v
e

a

l
i
v
e

r
u
n
.

T
h
e

#
:

s
i
d
e
b
a
r

u
s
e
d

t
o

p
o
l
l

\
`
/
a
p
i
/
c
h
a
t
/
s
t
a
t
u
s
\
`

o
n
c
e

p
e
r

v
i
s
i
b
l
e

s
e
s
s
i
o
n

o
n

a
n

#
:

i
n
t
e
r
v
a
l
;

t
h
i
s

i
s

t
h
e

p
u
s
h

f
o
r
m

o
f

t
h
e

s
a
m
e

q
u
e
s
t
i
o
n
.

E
a
c
h

l
i
s
t
e
n
e
r

h
o
l
d
s

#
:

a

q
u
e
u
e

c
a
r
r
y
i
n
g

t
h
e

f
u
l
l

s
e
t

-

a

l
i
s
t
e
n
e
r

t
h
a
t

f
a
l
l
s

b
e
h
i
n
d

k
e
e
p
s

t
h
e

#
:

f
r
e
s
h
e
s
t

s
n
a
p
s
h
o
t

a
n
d

d
r
o
p
s

t
h
e

i
n
t
e
r
m
e
d
i
a
t
e
s
,

s
o

a

s
l
o
w

r
e
a
d
e
r

c
a
n

o
n
l
y

#
:

e
v
e
r

b
e

m
o
m
e
n
t
a
r
i
l
y

s
t
a
l
e
,

n
e
v
e
r

w
e
d
g
e
d
.

_
l
i
v
e
_
l
i
s
t
e
n
e
r
s
:

s
e
t
[
a
s
y
n
c
i
o
.
Q
u
e
u
e
[
l
i
s
t
[
s
t
r
]
]
]

=

s
e
t
(
)

#
:

S
e
t

w
h
e
n

t
h
e

a
p
p

b
e
g
i
n
s

s
h
u
t
d
o
w
n
;

S
S
E

l
o
o
p
s

e
x
i
t

p
r
o
m
p
t
l
y

i
n
s
t
e
a
d

o
f

#
:

k
e
e
p
i
n
g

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

(
a
n
d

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
)

w
a
i
t
i
n
g

o
n

o
p
e
n

s
t
r
e
a
m
s
.

_
s
h
u
t
d
o
w
n

=

a
s
y
n
c
i
o
.
E
v
e
n
t
(
)

d
e
f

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

e
v
e
r
y

`
`
/
a
p
i
/
c
h
a
t
/
l
i
v
e
`
`

s
t
r
e
a
m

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
.
"
"
"

_
s
h
u
t
d
o
w
n
.
s
e
t
(
)

d
e
f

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
r
e
q
u
e
s
t
e
d
(
)

-
>

b
o
o
l
:

"
"
"
W
h
e
t
h
e
r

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

i
s

s
h
u
t
t
i
n
g

d
o
w
n

(
S
S
E

l
o
o
p
s

s
h
o
u
l
d

e
n
d
)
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

_
s
h
u
t
d
o
w
n
.
i
s
_
s
e
t
(
)

d
e
f

l
i
v
e
_
s
e
s
s
i
o
n
_
i
d
s
(
)

-
>

l
i
s
t
[
s
t
r
]
:

"
"
"
T
h
e

s
e
s
s
i
o
n

i
d
s

w
i
t
h

a

l
i
v
e

r
u
n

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

r
i
g
h
t

n
o
w
.

A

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
-
b
u
t
-
f
i
n
i
s
h
e
d

r
u
n

(
a

s
t
o
p
p
e
d

o
n
e

i
s

n
e
v
e
r

r
e
l
e
a
s
e
d
)

i
s

n
o
t

l
i
v
e
,

s
o

a

s
e
s
s
i
o
n

w
h
o
s
e

r
u
n

i
s

o
v
e
r

d
o
e
s

n
o
t

l
i
g
h
t

u
p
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

s
o
r
t
e
d
(

s
i
d

f
o
r

s
i
d
,

r
u
n

i
n

_
r
u
n
s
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

r
u
n
.
s
t
a
t
e

i
n

_
A
C
T
I
V
E
_
R
U
N
_
S
T
A
T
E
S

)

d
e
f

w
a
i
t
i
n
g
_
l
i
v
e
_
s
e
s
s
i
o
n
_
i
d
s
(
)

-
>

l
i
s
t
[
s
t
r
]
:

"
"
"
T
h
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

r
u
n
s

p
a
r
k
e
d

o
n

t
h
e

u
s
e
r
'
s

d
e
c
i
s
i
o
n

r
i
g
h
t

n
o
w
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

s
o
r
t
e
d
(
s
i
d

f
o
r

s
i
d
,

r
u
n

i
n

_
r
u
n
s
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

r
u
n
.
s
t
a
t
e

=
=

"
w
a
i
t
i
n
g
"
)

#
:

S
h
o
r
t
-
l
i
v
e
d

c
a
c
h
e

f
o
r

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

h
a
l
f

o
f

t
h
e

w
a
i
t
i
n
g

s
e
t
:

t
h
e

a
n
s
w
e
r

#
:

c
o
s
t
s

a

s
c
a
n

o
f

t
h
e

n
e
w
e
s
t

r
e
c
o
r
d
s
,

a
n
d

e
v
e
r
y

S
S
E

c
l
i
e
n
t

w
a
n
t
s

i
t
.

_
d
u
r
a
b
l
e
_
w
a
i
t
i
n
g
_
c
a
c
h
e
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
"
a
t
"
:

0
.
0
,

"
i
d
s
"
:

[
]
}

#
:

S
e
c
o
n
d
s

a

d
u
r
a
b
l
e
-
w
a
i
t
i
n
g

a
n
s
w
e
r

i
s

r
e
u
s
e
d

b
e
f
o
r
e

r
e
s
c
a
n
n
i
n
g
.

_
D
U
R
A
B
L
E
_
W
A
I
T
I
N
G
_
T
T
L

=

3
.
0

a
s
y
n
c

d
e
f

w
a
i
t
i
n
g
_
s
e
s
s
i
o
n
_
i
d
s
(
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
)

-
>

l
i
s
t
[
s
t
r
]
:

"
"
"
E
v
e
r
y

s
e
s
s
i
o
n

w
a
i
t
i
n
g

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
,

l
i
v
e

o
r

d
u
r
a
b
l
e
.

L
i
v
e

p
a
r
k
s

c
o
v
e
r

r
u
n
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

h
o
l
d
s
;

d
u
r
a
b
l
e

p
a
r
k
s

c
o
v
e
r

t
h
e

s
a
m
e

s
t
a
t
e

w
i
t
h

n
o

l
i
v
e

r
u
n
,

i
.
e
.

a

r
e
s
t
a
r
t

s
t
r
a
n
d
e
d

t
h
e

p
a
r
k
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

h
a
l
f

i
s

c
a
c
h
e
d

f
o
r

a

f
e
w

s
e
c
o
n
d
s

s
o

N

o
p
e
n

t
a
b
s

c
o
s
t

o
n
e

s
c
a
n
,

n
o
t

N
.

"
"
"

w
a
i
t
i
n
g

=

s
e
t
(
w
a
i
t
i
n
g
_
l
i
v
e
_
s
e
s
s
i
o
n
_
i
d
s
(
)
)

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

n
o
w

=

l
o
o
p
.
t
i
m
e
(
)

i
f

n
o
w

-

f
l
o
a
t
(
_
d
u
r
a
b
l
e
_
w
a
i
t
i
n
g
_
c
a
c
h
e
[
"
a
t
"
]
)

>

_
D
U
R
A
B
L
E
_
W
A
I
T
I
N
G
_
T
T
L
:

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
_
s
t
o
r
e

s
t
o
r
e

=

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
_
s
t
o
r
e
.
g
e
t
_
s
t
o
r
e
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

i
d
s

=

a
w
a
i
t

s
t
o
r
e
.
p
a
r
k
e
d
_
s
e
s
s
i
o
n
_
i
d
s
(
1
0
0
)

_
d
u
r
a
b
l
e
_
w
a
i
t
i
n
g
_
c
a
c
h
e
[
"
i
d
s
"
]

=

l
i
s
t
(
i
d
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
t
a
t
u
s

r
e
a
d

m
u
s
t

n
o
t

b
r
e
a
k

t
h
e

s
t
r
e
a
m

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
d
u
r
a
b
l
e

w
a
i
t
i
n
g

s
c
a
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

_
d
u
r
a
b
l
e
_
w
a
i
t
i
n
g
_
c
a
c
h
e
[
"
a
t
"
]

=

n
o
w

w
a
i
t
i
n
g
.
u
p
d
a
t
e
(
_
d
u
r
a
b
l
e
_
w
a
i
t
i
n
g
_
c
a
c
h
e
[
"
i
d
s
"
]
)

r
e
t
u
r
n

s
o
r
t
e
d
(
w
a
i
t
i
n
g
)

a
s
y
n
c

d
e
f

l
i
v
e
_
f
r
a
m
e
(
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

A
n
y
]
:

"
"
"
T
h
e

f
u
l
l

S
S
E

p
a
y
l
o
a
d
:

l
i
v
e

i
d
s

a
n
d

w
a
i
t
i
n
g

i
d
s
.

`
`
w
a
i
t
i
n
g
`
`

i
s

a

s
u
p
e
r
s
e
t

o
f

`
`
l
i
v
e
`
`

f
o
r

p
a
r
k
e
d
-
a
n
d
-
h
e
l
d

r
u
n
s

a
n
d

a
d
d
i
t
i
o
n
a
l
l
y

c
a
r
r
i
e
s

d
u
r
a
b
l
y

p
a
r
k
e
d

s
e
s
s
i
o
n
s

w
i
t
h

n
o

l
i
v
e

r
u
n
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
l
i
v
e
"
:

l
i
v
e
_
s
e
s
s
i
o
n
_
i
d
s
(
)
,

"
w
a
i
t
i
n
g
"
:

a
w
a
i
t

w
a
i
t
i
n
g
_
s
e
s
s
i
o
n
_
i
d
s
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
,

}

d
e
f

s
u
b
s
c
r
i
b
e
_
l
i
v
e
(
)

-
>

a
s
y
n
c
i
o
.
Q
u
e
u
e
[
l
i
s
t
[
s
t
r
]
]
:

"
"
"
R
e
g
i
s
t
e
r

a

l
i
s
t
e
n
e
r

f
o
r

t
h
e

l
i
v
e
-
s
e
s
s
i
o
n

s
e
t
,

p
r
i
m
e
d

w
i
t
h

i
t
s

c
u
r
r
e
n
t

v
a
l
u
e
.
"
"
"

q
u
e
u
e
:

a
s
y
n
c
i
o
.
Q
u
e
u
e
[
l
i
s
t
[
s
t
r
]
]

=

a
s
y
n
c
i
o
.
Q
u
e
u
e
(
m
a
x
s
i
z
e
=
1
)

q
u
e
u
e
.
p
u
t
_
n
o
w
a
i
t
(
l
i
v
e
_
s
e
s
s
i
o
n
_
i
d
s
(
)
)

_
l
i
v
e
_
l
i
s
t
e
n
e
r
s
.
a
d
d
(
q
u
e
u
e
)

r
e
t
u
r
n

q
u
e
u
e

d
e
f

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
_
l
i
v
e
(
q
u
e
u
e
:

a
s
y
n
c
i
o
.
Q
u
e
u
e
[
l
i
s
t
[
s
t
r
]
]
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
D
e
t
a
c
h

a

l
i
v
e
-
s
e
t

l
i
s
t
e
n
e
r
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
l
i
s
t
e
n
e
r
s
.
d
i
s
c
a
r
d
(
q
u
e
u
e
)

d
e
f

_
p
u
b
l
i
s
h
_
l
i
v
e
_
s
e
t
(
)

-
>

N
o
n
e
:

s
n
a
p
s
h
o
t

=

l
i
v
e
_
s
e
s
s
i
o
n
_
i
d
s
(
)

f
o
r

q
u
e
u
e

i
n

_
l
i
v
e
_
l
i
s
t
e
n
e
r
s
:

#

D
r
a
i
n

f
i
r
s
t
,

s
o

t
h
e

q
u
e
u
e

a
l
w
a
y
s

h
o
l
d
s

t
h
e

f
r
e
s
h
e
s
t

s
n
a
p
s
h
o
t

#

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

t
h
e

o
l
d
e
s
t

o
n
e

a

b
u
s
y

r
e
a
d
e
r

h
a
s

n
o
t

c
a
u
g
h
t

u
p

w
i
t
h
.

w
i
t
h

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
.
s
u
p
p
r
e
s
s
(
a
s
y
n
c
i
o
.
Q
u
e
u
e
E
m
p
t
y
)
:

w
h
i
l
e

T
r
u
e
:

q
u
e
u
e
.
g
e
t
_
n
o
w
a
i
t
(
)

w
i
t
h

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
.
s
u
p
p
r
e
s
s
(
a
s
y
n
c
i
o
.
Q
u
e
u
e
F
u
l
l
)
:

q
u
e
u
e
.
p
u
t
_
n
o
w
a
i
t
(
s
n
a
p
s
h
o
t
)

#
:

T
h
e

l
a
s
t

o
u
t
c
o
m
e

o
f

o
n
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

r
u
n
,

k
e
p
t

a
f
t
e
r

t
h
e

r
u
n

i
t
s
e
l
f

i
s

#
:

r
e
l
e
a
s
e
d
.

`
`
/
a
p
i
/
c
h
a
t
/
s
t
a
t
u
s
`
`

r
e
a
d
s

t
h
i
s
,

s
o

a

c
l
i
e
n
t

t
h
a
t

p
o
l
l
s

#
:

a
f
t
e
r

t
h
e

t
u
r
n

e
n
d
e
d

s
t
i
l
l

l
e
a
r
n
s

w
h
e
t
h
e
r

i
t

f
a
i
l
e
d

a
n
d

w
h
y

-

w
h
i
c
h

#
:

i
s

w
h
a
t

r
a
i
s
e
s

t
h
e

f
a
i
l
u
r
e

n
o
t
i
c
e
.

B
o
u
n
d
e
d
,

o
l
d
e
s
t

f
i
r
s
t
:

a

f
a
i
l
e
d

#
:

t
u
r
n

i
s

a
l
s
o

w
r
i
t
t
e
n

t
o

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

r
e
c
o
r
d
,

s
o

a

d
r
o
p
p
e
d

#
:

o
u
t
c
o
m
e

c
o
s
t
s

t
h
e

n
o
t
i
c
e
,

n
e
v
e
r

t
h
e

t
u
r
n
.

_
o
u
t
c
o
m
e
s
:

O
r
d
e
r
e
d
D
i
c
t
[
s
t
r
,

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

=

O
r
d
e
r
e
d
D
i
c
t
(
)

#
:

H
o
w

m
a
n
y

t
e
r
m
i
n
a
l

o
u
t
c
o
m
e
s

t
o

k
e
e
p
.

S
i
z
e
d

f
o
r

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
s

a

p
e
r
s
o
n

#
:

h
a
s

o
p
e
n
,

n
o
t

f
o
r

e
v
e
r
y

s
e
s
s
i
o
n

e
v
e
r
.

_
O
U
T
C
O
M
E
_
H
I
S
T
O
R
Y

=

1
2
8

#
:

T
h
e

s
t
a
t
e
s

a

r
u
n

c
a
n
n
o
t

l
e
a
v
e
:

i
t

i
s

o
v
e
r
,

a
n
d

n
o
t
h
i
n
g

i
s

c
o
m
i
n
g
.

_
T
E
R
M
I
N
A
L
_
S
T
A
T
E
S

=

f
r
o
z
e
n
s
e
t
(
{
"
d
o
n
e
"
,

"
f
a
i
l
e
d
"
}
)

#
:

T
h
e

s
t
a
t
e
s

i
n

w
h
i
c
h

a

r
u
n

i
s

a
c
t
i
v
e
l
y

o
c
c
u
p
y
i
n
g

i
t
s

s
e
s
s
i
o
n
.

A

p
a
r
k
e
d

#
:

r
u
n

i
s

i
n

`
`
w
a
i
t
i
n
g
`
`
;

a

f
i
n
i
s
h
e
d

o
r

s
t
o
p
p
e
d

r
u
n

i
s

n
o
t

l
i
v
e

a
t

a
l
l
.

_
A
C
T
I
V
E
_
R
U
N
_
S
T
A
T
E
S

=

f
r
o
z
e
n
s
e
t
(
{
"
r
u
n
n
i
n
g
"
,

"
w
a
i
t
i
n
g
"
}
)

#
:

D
e
l
e
g
a
t
i
o
n

c
a
l
l
s

w
h
o
s
e

e
x
e
c
u
t
i
o
n

r
u
n
s

a

p
e
e
r
.

W
h
e
n

a

p
e
e
r

p
a
r
k
s

o
n

i
t
s

#
:

o
w
n

g
a
t
e
d

c
a
l
l
,

t
h
e

l
i
b
r
a
r
y

r
a
i
s
e
s

t
h
e

s
u
s
p
e
n
s
i
o
n

i
n
t
o

t
h
e

p
a
r
e
n
t
'
s

r
u
n

#
:

k
e
y
e
d

b
y

t
h
i
s

c
a
l
l
'
s

i
d

-

t
h
e

p
a
r
e
n
t
'
s

p
e
n
d
i
n
g

e
n
t
r
y

i
s

s
y
n
t
h
e
s
i
z
e
d
,

a
n
d

#
:

t
h
e

p
e
e
r
'
s

r
e
a
l

c
a
l
l
s

s
i
t

o
n

i
t
s

t
a
s
k

h
a
n
d
l
e

i
n
s
t
e
a
d
.

_
D
E
L
E
G
A
T
I
O
N
_
T
O
O
L
S

=

f
r
o
z
e
n
s
e
t
(
{
"
t
a
s
k
"
,

"
d
e
l
e
g
a
t
e
"
,

"
a
s
s
i
g
n
_
t
a
s
k
"
}
)

#
:

O
r
i
g
i
n

p
r
e
f
i
x

a

r
u
n
a
w
a
y
-
g
u
a
r
d

p
a
u
s
e

r
e
c
o
r
d
s

o
n

i
t
s

p
a
r
k
e
d

c
a
l
l
.

_
G
U
A
R
D
_
O
R
I
G
I
N
_
P
R
E
F
I
X

=

"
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
.
r
u
n
a
w
a
y
-
g
u
a
r
d
"

#
:

W
h
a
t

t
h
e

f
a
b
r
i
c
a
t
i
o
n

g
a
t
e

d
e
c
i
d
e
d
:

t
h
e

c
o
r
r
e
c
t
e
d

p
r
o
m
p
t

t
o

r
e
t
r
y

w
i
t
h
,

#
:

t
h
i
s

s
e
n
t
i
n
e
l

w
h
e
n

t
h
e

t
u
r
n

m
u
s
t

f
a
i
l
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

t
h
e
r
e

i
s

n
o
t
h
i
n
g

t
o

#
:

c
o
r
r
e
c
t
.

c
l
a
s
s

_
G
a
t
e
F
a
i
l
e
d
:

"
"
"
A

t
u
r
n

t
h
a
t

m
u
s
t

f
a
i
l
,

d
i
s
t
i
n
g
u
i
s
h
e
d

f
r
o
m

a

c
o
r
r
e
c
t
e
d

p
r
o
m
p
t
.
"
"
"

d
e
f

_
_
r
e
p
r
_
_
(
s
e
l
f
)

-
>

s
t
r
:

#

p
r
a
g
m
a
:

n
o

c
o
v
e
r

-

d
e
b
u
g
g
i
n
g

a
i
d

r
e
t
u
r
n

"
<
g
a
t
e
:

f
a
i
l
e
d
>
"

_
G
A
T
E
_
F
A
I
L
E
D

=

_
G
a
t
e
F
a
i
l
e
d
(
)

#
:

H
o
w

m
a
n
y

t
i
m
e
s

o
n
e

t
u
r
n

i
s

c
o
r
r
e
c
t
e
d

f
o
r

n
a
r
r
a
t
i
n
g

t
o
o
l

r
e
s
u
l
t
s

i
t

#
:

n
e
v
e
r

c
a
l
l
e
d

f
o
r
,

b
e
f
o
r
e

t
h
e

t
u
r
n

f
a
i
l
s
.

T
w
o

c
o
r
r
e
c
t
i
o
n
s

i
s

a

m
o
d
e
l

#
:

t
h
a
t

h
e
a
r
d

t
h
e

i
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

a
n
d

i
g
n
o
r
e
d

i
t

t
w
i
c
e
;

m
o
r
e

i
s

a

l
o
o
p
.

_
F
A
B
R
I
C
A
T
I
O
N
_
R
E
T
R
I
E
S

=

2

#
:

H
o
w

m
u
c
h

o
f

t
h
e

i
n
v
e
n
t
e
d

t
o
o
l
-
r
e
s
u
l
t

t
e
x
t

i
s

q
u
o
t
e
d

b
a
c
k

t
o

t
h
e

#
:

m
o
d
e
l
.

E
n
o
u
g
h

t
o

r
e
c
o
g
n
i
s
e

i
t
s

o
w
n

w
o
r
d
s
,

n
o
t

s
o

m
u
c
h

t
h
a
t

t
h
e

#
:

c
o
r
r
e
c
t
i
o
n

i
s

a
n
o
t
h
e
r

w
a
l
l

o
f

J
S
O
N
.

_
F
A
B
R
I
C
A
T
I
O
N
_
Q
U
O
T
E
_
C
H
A
R
S

=

4
0
0

d
e
f

_
v
o
i
c
e
_
t
u
r
n
_
n
o
t
e
s
(
m
e
s
s
a
g
e
s
:

l
i
s
t
[
A
n
y
]
)

-
>

l
i
s
t
[
A
n
y
]
:

"
"
"
M
o
v
e

b
e
r
g
'
s

f
a
i
l
u
r
e

n
o
t
e
s

f
r
o
m

t
h
e

m
o
d
e
l
'
s

v
o
i
c
e

i
n
t
o

b
e
r
g
'
s
.

A

n
o
t
e

b
e
f
o
r
e

t
o
d
a
y

w
a
s

w
r
i
t
t
e
n

a
s

a

`
`
M
o
d
e
l
R
e
s
p
o
n
s
e
`
`

w
i
t
h

a

`
`
T
e
x
t
P
a
r
t
`
`
,

w
h
i
c
h

i
s

t
h
e

M
O
D
E
L
'
s

v
o
i
c
e
:

t
h
e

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

r
e
a
d

a
s

t
h
e

a
g
e
n
t

e
x
p
l
a
i
n
i
n
g

i
t
s

o
w
n

f
a
i
l
u
r
e
.

I
t

i
s

a

s
t
a
t
e
m
e
n
t

b
e
r
g

m
a
k
e
s

A
B
O
U
T

t
h
e

t
u
r
n
,

a
n
d

i
t

b
e
l
o
n
g
s

i
n

t
h
e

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
'
s

v
o
i
c
e

a
s

a

s
y
s
t
e
m

p
r
o
m
p
t

p
a
r
t

-

w
h
i
c
h

i
s

a
l
s
o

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

U
I

r
e
n
d
e
r

i
t

a
s

a

S
y
s
t
e
m

b
u
b
b
l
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
n

a
n
s
w
e
r
.

R
e
a
d
-
s
i
d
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

w
r
i
t
e
-
s
i
d
e
,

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

n
o
t
e
s

a
l
r
e
a
d
y

s
t
o
r
e
d

a
r
e

i
n

t
h
e

w
r
o
n
g

v
o
i
c
e

a
n
d

r
e
w
r
i
t
i
n
g

t
h
e

r
e
c
o
r
d

t
o

f
i
x

a

d
i
s
p
l
a
y

w
o
u
l
d

b
e

a

d
a
t
a

c
h
a
n
g
e

f
o
r

a

c
o
s
m
e
t
i
c

o
n
e
.

A
p
p
l
i
e
d

b
e
s
i
d
e

t
h
e

t
o
o
l
-
r
e
s
u
l
t

s
t
r
i
p
,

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
n
e

p
a
t
h

a

r
e
s
t
o
r
e

t
a
k
e
s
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
s
:

T
h
e

p
a
s
s
'
s

m
e
s
s
a
g
e
s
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
a
m
e

m
e
s
s
a
g
e
s

w
i
t
h

e
v
e
r
y

n
o
t
e

r
e
-
v
o
i
c
e
d
.

"
"
"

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
.
m
e
s
s
a
g
e
s

i
m
p
o
r
t

M
o
d
e
l
R
e
q
u
e
s
t
,

S
y
s
t
e
m
P
r
o
m
p
t
P
a
r
t

v
o
i
c
e
d
:

l
i
s
t
[
A
n
y
]

=

[
]

f
o
r

m
e
s
s
a
g
e

i
n

m
e
s
s
a
g
e
s
:

i
f

g
e
t
a
t
t
r
(
m
e
s
s
a
g
e
,

"
k
i
n
d
"
,

N
o
n
e
)

!
=

"
r
e
s
p
o
n
s
e
"
:

v
o
i
c
e
d
.
a
p
p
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

c
o
n
t
i
n
u
e

p
a
r
t
s

=

l
i
s
t
(
g
e
t
a
t
t
r
(
m
e
s
s
a
g
e
,

"
p
a
r
t
s
"
,

N
o
n
e
)

o
r

[
]
)

i
f

n
o
t

p
a
r
t
s

o
r

n
o
t

a
l
l
(
_
i
s
_
t
u
r
n
_
n
o
t
e
_
p
a
r
t
(
p
a
r
t
)

f
o
r

p
a
r
t

i
n

p
a
r
t
s
)
:

v
o
i
c
e
d
.
a
p
p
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

c
o
n
t
i
n
u
e

v
o
i
c
e
d
.
a
p
p
e
n
d
(

M
o
d
e
l
R
e
q
u
e
s
t
(

p
a
r
t
s
=
[

S
y
s
t
e
m
P
r
o
m
p
t
P
a
r
t
(
c
o
n
t
e
n
t
=
s
t
r
(
g
e
t
a
t
t
r
(
p
a
r
t
,

"
c
o
n
t
e
n
t
"
,

"
"
)
)
)

f
o
r

p
a
r
t

i
n

p
a
r
t
s

]

)

)

r
e
t
u
r
n

v
o
i
c
e
d

d
e
f

_
i
s
_
t
u
r
n
_
n
o
t
e
_
p
a
r
t
(
p
a
r
t
:

A
n
y
)

-
>

b
o
o
l
:

"
"
"
W
h
e
t
h
e
r

a

p
a
r
t

i
s

o
n
e

o
f

b
e
r
g
'
s

f
a
i
l
u
r
e

n
o
t
e
s
.

:
p
a
r
a
m

p
a
r
t
:

O
n
e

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
r
u
e

w
h
e
n

i
t

i
s

a

n
o
t
e
,

b
y

t
h
e

t
e
x
t

o
n
l
y

n
o
t
e
s

c
a
r
r
y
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

t
y
p
e
(
p
a
r
t
)
.
_
_
n
a
m
e
_
_

=
=

"
T
e
x
t
P
a
r
t
"

a
n
d

"
T
h
i
s

t
u
r
n

f
a
i
l
e
d
:
"

i
n

s
t
r
(

g
e
t
a
t
t
r
(
p
a
r
t
,

"
c
o
n
t
e
n
t
"
,

"
"
)

o
r

"
"

)

d
e
f

_
s
t
r
i
p
_
t
o
o
l
_
r
e
s
u
l
t
_
t
e
x
t
(
m
e
s
s
a
g
e
s
:

l
i
s
t
[
A
n
y
]
)

-
>

l
i
s
t
[
A
n
y
]
:

"
"
"
D
r
o
p

p
r
o
s
e

p
a
r
t
s

t
h
a
t

a
r
e

r
e
a
l
l
y

t
o
o
l

o
u
t
p
u
t
,

b
e
f
o
r
e

r
e
c
o
r
d
i
n
g
.

A

r
e
p
l
a
y
e
d

p
a
s
s

-

a

p
a
r
k
e
d

r
u
n

r
e
s
u
m
e
d

f
r
o
m

i
t
s

r
e
c
o
r
d

-

h
a
n
d
s

t
h
e

m
o
d
e
l

t
h
e

c
a
l
l
s

i
t

a
l
r
e
a
d
y

m
a
d
e
,

a
n
d

t
h
e

t
o
o
l
s
e
t
'
s

r
e
s
u
l
t
s

c
o
m
e

b
a
c
k

f
o
l
d
e
d

i
n
t
o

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
'
s

o
w
n

t
e
x
t
:

o
n
e

a
s
s
i
s
t
a
n
t

m
e
s
s
a
g
e

c
a
r
r
y
i
n
g

9
3

K
B

o
f

f
i
l
e

c
o
n
t
e
n
t
s

n
e
x
t

t
o

t
h
e

2
5

t
o
o
l

c
a
l
l
s

t
h
a
t

p
r
o
d
u
c
e
d

t
h
e
m
.

R
e
c
o
r
d
e
d

t
h
a
t

w
a
y
,

a

r
e
s
t
o
r
e

r
e
n
d
e
r
s

i
t

a
s

a
g
e
n
t

p
r
o
s
e
,

w
h
i
c
h

i
s

t
h
e

r
a
w
-
J
S
O
N

w
a
l
l

t
h
e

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

s
h
o
w
e
d
.

T
h
o
s
e

r
e
s
u
l
t
s

b
e
l
o
n
g

t
o

t
h
e

r
e
q
u
e
s
t

m
e
s
s
a
g
e

a
n
s
w
e
r
i
n
g

t
h
e

c
a
l
l
s
,

n
e
v
e
r

t
o

t
h
e

m
o
d
e
l
'
s

w
o
r
d
s
,

s
o

t
h
e

p
a
r
t

i
s

n
o
t

w
r
i
t
t
e
n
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
s
:

T
h
e

p
a
s
s
'
s

m
e
s
s
a
g
e
s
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
a
m
e

m
e
s
s
a
g
e
s

w
i
t
h

t
o
o
l
-
r
e
s
u
l
t

p
r
o
s
e

r
e
m
o
v
e
d
.

"
"
"

m
a
r
k
e
r

=

"
<
f
u
n
c
t
i
o
n
_
r
e
s
u
l
t
s
>
"

f
o
r

m
e
s
s
a
g
e

i
n

m
e
s
s
a
g
e
s
:

p
a
r
t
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
m
e
s
s
a
g
e
,

"
p
a
r
t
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

n
o
t

p
a
r
t
s

o
r

g
e
t
a
t
t
r
(
m
e
s
s
a
g
e
,

"
k
i
n
d
"
,

N
o
n
e
)

!
=

"
r
e
s
p
o
n
s
e
"
:

c
o
n
t
i
n
u
e

k
e
p
t

=

[

p
a
r
t

f
o
r

p
a
r
t

i
n

p
a
r
t
s

i
f

n
o
t

_
i
s
_
t
o
o
l
_
r
e
s
u
l
t
_
t
e
x
t
(
p
a
r
t
,

m
a
r
k
e
r
)

]

i
f

l
e
n
(
k
e
p
t
)

!
=

l
e
n
(
p
a
r
t
s
)
:

m
e
s
s
a
g
e
.
p
a
r
t
s

=

k
e
p
t

r
e
t
u
r
n

m
e
s
s
a
g
e
s

d
e
f

_
i
s
_
t
o
o
l
_
r
e
s
u
l
t
_
t
e
x
t
(
p
a
r
t
:

A
n
y
,

m
a
r
k
e
r
:

s
t
r
)

-
>

b
o
o
l
:

"
"
"
W
h
e
t
h
e
r

a

p
a
r
t

i
s

t
o
o
l

o
u
t
p
u
t

f
o
l
d
e
d

i
n
t
o

a

m
e
s
s
a
g
e
'
s

p
r
o
s
e
.

:
p
a
r
a
m

p
a
r
t
:

O
n
e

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
.

:
p
a
r
a
m

m
a
r
k
e
r
:

T
h
e

t
o
o
l
s
e
t
'
s

o
w
n

r
e
s
u
l
t
-
w
r
a
p
p
e
r

o
p
e
n
i
n
g

t
a
g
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
r
u
e

w
h
e
n

t
h
e

p
a
r
t

i
s

t
e
x
t

a
n
d

i
t
s

c
o
n
t
e
n
t

i
s

t
o
o
l

o
u
t
p
u
t
.

"
"
"

i
f

t
y
p
e
(
p
a
r
t
)
.
_
_
n
a
m
e
_
_

!
=

"
T
e
x
t
P
a
r
t
"
:

r
e
t
u
r
n

F
a
l
s
e

c
o
n
t
e
n
t

=

g
e
t
a
t
t
r
(
p
a
r
t
,

"
c
o
n
t
e
n
t
"
,

N
o
n
e
)

r
e
t
u
r
n

i
s
i
n
s
t
a
n
c
e
(
c
o
n
t
e
n
t
,

s
t
r
)

a
n
d

m
a
r
k
e
r

i
n

c
o
n
t
e
n
t

#
:

H
o
w

l
o
n
g

a

n
a
m
e
d

c
a
l
l
'
s

a
r
g
u
m
e
n
t
s

m
a
y

r
u
n

i
n

t
h
e

o
p
e
r
a
t
o
r
'
s

n
o
t
e
.

_
M
A
X
_
N
A
M
E
D
_
A
R
G
S
_
C
H
A
R
S

=

8
0

d
e
f

_
s
h
o
r
t
_
a
r
g
s
(
c
a
l
l
:

A
n
y
)

-
>

s
t
r
:

#

n
o
i
n
s
p
e
c
t
i
o
n

u
n
r
e
s
o
l
v
e
d
-
r
e
f
e
r
e
n
c
e
s

"
"
"
A

c
a
l
l
'
s

a
r
g
u
m
e
n
t
s

i
n

o
n
e

s
h
o
r
t

l
i
n
e
,

f
o
r

n
a
m
i
n
g

i
t

t
o

t
h
e

m
o
d
e
l
.

A

n
a
m
e

p
l
u
s

t
h
e

k
e
y

i
t

t
o
u
c
h
e
d
:

`
`
r
e
a
d
_
f
i
l
e
(
/
p
a
t
h
/
a
.
p
y
)
`
`
.

E
n
o
u
g
h

f
o
r

t
h
e

m
o
d
e
l

t
o

k
n
o
w

W
H
I
C
H

c
a
l
l

w
e
n
t

u
n
v
e
r
i
f
i
e
d

a
n
d

r
e
-
r
u
n

i
t
,

w
i
t
h
o
u
t

e
c
h
o
i
n
g

a

w
h
o
l
e

a
r
g
u
m
e
n
t

b
l
o
b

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
m
p
t
.

:
p
a
r
a
m

c
a
l
l
:

T
h
e

u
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
T
o
o
l
C
a
l
l
P
a
r
t
`
`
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

c
a
l
l
'
s

a
r
g
u
m
e
n
t
s
,

t
r
u
n
c
a
t
e
d
.

"
"
"

t
r
y
:

r
a
w

=

j
s
o
n
.
d
u
m
p
s
(
g
e
t
a
t
t
r
(
c
a
l
l
,

"
a
r
g
s
"
,

N
o
n
e
)

o
r

{
}
,

d
e
f
a
u
l
t
=
s
t
r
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

n
a
m
i
n
g

o
n
l
y

r
a
w

=

"
{
.
.
.
}
"

i
f

l
e
n
(
r
a
w
)

>

_
M
A
X
_
N
A
M
E
D
_
A
R
G
S
_
C
H
A
R
S
:

r
e
t
u
r
n

f
"
{
r
a
w
[
:

_
M
A
X
_
N
A
M
E
D
_
A
R
G
S
_
C
H
A
R
S

-

3
]
}
.
.
.
"

r
e
t
u
r
n

r
a
w

d
e
f

c
l
o
s
e
_
u
n
p
r
o
c
e
s
s
e
d
_
t
o
o
l
_
c
a
l
l
s
(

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
:

A
n
y
,

k
n
o
w
n
_
r
e
t
u
r
n
s
:

A
n
y

)

-
>

l
i
s
t
[
s
t
r
]
:

"
"
"
C
l
o
s
e

o
u
t

t
o
o
l

c
a
l
l
s

a

c
r
a
s
h
e
d

p
a
s
s

l
e
f
t

u
n
a
n
s
w
e
r
e
d
.

A

t
u
r
n

i
n
t
e
r
r
u
p
t
e
d

b
e
t
w
e
e
n

"
t
h
e

m
o
d
e
l

c
a
l
l
e
d

t
h
e
s
e

t
o
o
l
s
"

a
n
d

"
t
h
e
i
r

r
e
s
u
l
t
s

c
a
m
e

b
a
c
k
"

l
e
a
v
e
s

c
a
l
l
s

w
i
t
h

n
o

a
n
s
w
e
r

i
n

t
h
e

h
i
s
t
o
r
y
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

t
h
e
n

R
E
F
U
S
E
S

e
v
e
r
y

l
a
t
e
r

t
u
r
n
:

"
C
a
n
n
o
t

p
r
o
v
i
d
e

a

n
e
w

u
s
e
r

p
r
o
m
p
t

w
h
e
n

t
h
e

m
e
s
s
a
g
e

h
i
s
t
o
r
y

c
o
n
t
a
i
n
s

u
n
p
r
o
c
e
s
s
e
d

t
o
o
l

c
a
l
l
s
.
"

T
h
a
t

i
s

n
o
t

a

r
a
r
e

s
t
a
t
e

-

i
t

i
s

w
h
a
t

a

r
e
l
o
a
d
e
d

d
e
v

s
e
r
v
e
r
,

a

c
r
a
s
h

o
r

a

s
t
o
p
p
e
d

r
u
n

l
e
a
v
e
s

b
e
h
i
n
d

-

a
n
d

i
t

b
l
o
c
k
e
d

e
v
e
r
y

s
e
n
d

f
r
o
m

t
h
e
n

o
n
,

w
h
i
c
h

r
e
a
d
s

t
o

t
h
e

u
s
e
r

a
s

t
h
e

c
h
a
t

d
y
i
n
g

s
i
l
e
n
t
l
y
.

T
h
e

r
e
m
e
d
y

i
s

t
h
e

o
n
e

t
h
e

e
r
r
o
r

i
t
s
e
l
f

n
a
m
e
s
,

t
a
k
e
n

i
n

t
h
e

o
r
d
e
r

t
h
a
t

p
r
e
s
e
r
v
e
s

w
o
r
k
:

a

c
a
l
l

w
h
o
s
e

r
e
s
u
l
t

w
a
s

a
l
r
e
a
d
y

R
E
C
O
R
D
E
D

i
s

c
l
o
s
e
d

w
i
t
h

t
h
a
t

r
e
s
u
l
t
,

s
o

t
h
e

m
o
d
e
l

k
e
e
p
s

w
h
a
t

i
t

r
e
a
d
.

A

c
a
l
l

w
h
o
s
e

r
e
s
u
l
t

w
a
s

n
e
v
e
r

r
e
c
o
r
d
e
d

i
s

c
l
o
s
e
d

w
i
t
h

a

n
o
t
e

s
a
y
i
n
g

s
o
.

T
h
e

r
e
t
u
r
n

v
a
l
u
e

i
s

t
h
e

p
a
r
t

t
h
a
t

m
a
t
t
e
r
s

m
o
r
e

t
h
a
n

t
h
e

r
e
p
a
i
r
.

M
a
k
i
n
g

t
h
e

h
i
s
t
o
r
y

c
o
n
s
i
s
t
e
n
t

m
a
k
e
s

t
h
e

t
u
r
n

L
E
G
A
L
;

i
t

d
o
e
s

n
o
t

m
a
k
e

t
h
e

m
o
d
e
l

a
c
k
n
o
w
l
e
d
g
e

t
h
e

g
a
p
.

O
b
s
e
r
v
e
d
:

2
5

c
a
l
l
s

c
l
o
s
e
d
,

2
2

w
i
t
h

r
e
a
l

r
e
s
u
l
t
s

a
n
d

3

w
i
t
h
o
u
t
,

a
n
d

t
h
e

n
e
x
t

p
a
s
s

r
e
p
o
r
t
e
d

t
h
e

w
o
r
k

f
i
n
i
s
h
e
d

w
i
t
h
o
u
t

r
e
-
r
u
n
n
i
n
g

a
n
y
t
h
i
n
g

-

t
h
e

2
2

r
e
a
l

r
e
s
u
l
t
s

o
u
t
w
e
i
g
h
e
d

t
h
e

3

n
o
t
e
s

i
n

t
h
e

m
o
d
e
l
'
s

r
e
a
d
i
n
g
.

S
o

t
h
e

n
a
m
e
s

o
f

t
h
e

c
a
l
l
s

c
l
o
s
e
d

W
I
T
H
O
U
T

a

r
e
c
o
r
d
e
d

r
e
s
u
l
t

a
r
e

r
e
t
u
r
n
e
d
,

a
n
d

t
h
e

c
a
l
l
e
r

n
a
m
e
s

t
h
e
m

t
o

t
h
e

m
o
d
e
l

e
x
p
r
e
s
s
l
y
:

t
o
o
l
-
r
e
t
u
r
n

p
r
o
s
e

i
s

o
n
e

v
o
i
c
e

a
m
o
n
g

m
a
n
y
,

a
n

o
p
e
r
a
t
o
r

i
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

i
s

t
h
e

o
n
e

t
h
e

m
o
d
e
l

w
i
l
l

n
o
t

a
r
g
u
e

w
i
t
h
.

:
p
a
r
a
m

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
:

T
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
,

m
u
t
a
t
e
d

i
n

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

k
n
o
w
n
_
r
e
t
u
r
n
s
:

`
`
{
t
o
o
l
_
c
a
l
l
_
i
d
:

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
P
a
r
t
}
`
`

r
e
c
o
v
e
r
e
d

f
r
o
m

t
h
e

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

a
n
d

a
n
y

e
a
r
l
i
e
r

p
a
s
s
.

:
r
e
t
u
r
n
:

H
u
m
a
n
-
r
e
a
d
a
b
l
e

n
a
m
e
s

o
f

t
h
e

c
a
l
l
s

c
l
o
s
e
d

w
i
t
h
o
u
t

a

r
e
c
o
r
d
e
d

r
e
s
u
l
t
;

e
m
p
t
y

w
h
e
n

e
v
e
r
y

c
l
o
s
e
d

c
a
l
l

h
a
d

o
n
e
.

"
"
"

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
.
m
e
s
s
a
g
e
s

i
m
p
o
r
t

M
o
d
e
l
R
e
q
u
e
s
t
,

T
o
o
l
C
a
l
l
P
a
r
t
,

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
P
a
r
t

m
e
s
s
a
g
e
s

=

l
i
s
t
(
g
e
t
a
t
t
r
(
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
,

"
m
e
s
s
a
g
e
s
"
,

N
o
n
e
)

o
r

[
]
)

i
f

n
o
t

m
e
s
s
a
g
e
s
:

r
e
t
u
r
n

[
]

a
n
s
w
e
r
e
d
:

s
e
t
[
s
t
r
]

=

s
e
t
(
)

f
o
r

m
e
s
s
a
g
e

i
n

m
e
s
s
a
g
e
s
:

i
f

g
e
t
a
t
t
r
(
m
e
s
s
a
g
e
,

"
k
i
n
d
"
,

"
"
)

!
=

"
r
e
q
u
e
s
t
"
:

c
o
n
t
i
n
u
e

f
o
r

p
a
r
t

i
n

g
e
t
a
t
t
r
(
m
e
s
s
a
g
e
,

"
p
a
r
t
s
"
,

N
o
n
e
)

o
r

[
]
:

c
a
l
l
_
i
d

=

g
e
t
a
t
t
r
(
p
a
r
t
,

"
t
o
o
l
_
c
a
l
l
_
i
d
"
,

N
o
n
e
)

i
f

i
s
i
n
s
t
a
n
c
e
(
p
a
r
t
,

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
P
a
r
t
)

a
n
d

c
a
l
l
_
i
d
:

a
n
s
w
e
r
e
d
.
a
d
d
(
c
a
l
l
_
i
d
)

#

O
n
l
y

t
h
e

L
A
S
T

a
s
s
i
s
t
a
n
t

m
e
s
s
a
g
e

c
a
n

h
o
l
d

u
n
p
r
o
c
e
s
s
e
d

c
a
l
l
s
:

a
n

#

e
a
r
l
i
e
r

o
n
e

i
s

a
l
w
a
y
s

f
o
l
l
o
w
e
d

b
y

t
h
e

r
e
q
u
e
s
t

t
h
a
t

a
n
s
w
e
r
e
d

i
t
.

o
p
e
n
_
c
a
l
l
s
:

l
i
s
t
[
T
o
o
l
C
a
l
l
P
a
r
t
]

=

[
]

f
o
r

m
e
s
s
a
g
e

i
n

r
e
v
e
r
s
e
d
(
m
e
s
s
a
g
e
s
)
:

i
f

g
e
t
a
t
t
r
(
m
e
s
s
a
g
e
,

"
k
i
n
d
"
,

"
"
)

!
=

"
r
e
s
p
o
n
s
e
"
:

c
o
n
t
i
n
u
e

f
o
r

p
a
r
t

i
n

g
e
t
a
t
t
r
(
m
e
s
s
a
g
e
,

"
p
a
r
t
s
"
,

N
o
n
e
)

o
r

[
]
:

i
f

n
o
t

i
s
i
n
s
t
a
n
c
e
(
p
a
r
t
,

T
o
o
l
C
a
l
l
P
a
r
t
)
:

c
o
n
t
i
n
u
e

i
f

g
e
t
a
t
t
r
(
p
a
r
t
,

"
t
o
o
l
_
c
a
l
l
_
i
d
"
,

N
o
n
e
)

i
n

a
n
s
w
e
r
e
d
:

c
o
n
t
i
n
u
e

o
p
e
n
_
c
a
l
l
s
.
a
p
p
e
n
d
(
p
a
r
t
)

b
r
e
a
k

i
f

n
o
t

o
p
e
n
_
c
a
l
l
s
:

r
e
t
u
r
n

[
]

r
e
t
u
r
n
s
:

l
i
s
t
[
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
P
a
r
t
]

=

[
]

u
n
v
e
r
i
f
i
e
d
:

l
i
s
t
[
s
t
r
]

=

[
]

f
o
r

c
a
l
l

i
n

o
p
e
n
_
c
a
l
l
s
:

c
a
l
l
_
i
d

=

s
t
r
(
g
e
t
a
t
t
r
(
c
a
l
l
,

"
t
o
o
l
_
c
a
l
l
_
i
d
"
,

"
"
)
)

r
e
c
o
r
d
e
d

=

k
n
o
w
n
_
r
e
t
u
r
n
s
.
g
e
t
(
c
a
l
l
_
i
d
)

i
f

k
n
o
w
n
_
r
e
t
u
r
n
s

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

r
e
c
o
r
d
e
d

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
t
u
r
n
s
.
a
p
p
e
n
d
(
r
e
c
o
r
d
e
d
)

c
o
n
t
i
n
u
e

u
n
v
e
r
i
f
i
e
d
.
a
p
p
e
n
d
(

f
"
{
g
e
t
a
t
t
r
(
c
a
l
l
,

'
t
o
o
l
_
n
a
m
e
'
,

'
t
o
o
l
'
)
}
(
{
_
s
h
o
r
t
_
a
r
g
s
(
c
a
l
l
)
}
)
"

)

#

T
h
e

r
e
s
u
l
t

w
a
s

n
e
v
e
r

r
e
c
o
r
d
e
d
:

s
a
y

s
o

D
I
R
E
C
T
I
V
E
L
Y
,

n
o
t

a
s

a
n

#

a
s
i
d
e
.

T
h
e

w
o
r
d
i
n
g

h
e
r
e

i
s

t
h
e

w
h
o
l
e

f
i
x
.

A

s
o
f
t

n
o
t
e

(
"
r
e
-
r
u
n

#

i
t

i
f

y
o
u

s
t
i
l
l

n
e
e
d

i
t
"
)

r
e
a
d
s

a
s

o
p
t
i
o
n
a
l

n
e
x
t

t
o

t
h
e

p
a
s
s
'
s

#

o
w
n

p
r
o
s
e

c
l
a
i
m
i
n
g

t
h
e

w
o
r
k

w
a
s

d
o
n
e

-

w
h
i
c
h

i
s

e
x
a
c
t
l
y

w
h
a
t

#

h
a
p
p
e
n
e
d
:

t
h
e

m
o
d
e
l

r
e
p
o
r
t
e
d

a

f
i
l
e

a
s

w
r
i
t
t
e
n

o
n

t
h
e

s
t
r
e
n
g
t
h

#

o
f

p
r
o
s
e

i
t

h
a
d

w
r
i
t
t
e
n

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
a
l
l

w
a
s

e
v
e
r

a
n
s
w
e
r
e
d
.

T
h
e

#

n
o
t
e

h
a
s

t
o

n
a
m
e

t
h
e

w
o
r
k

U
N
V
E
R
I
F
I
E
D

a
n
d

f
o
r
b
i
d

r
e
p
o
r
t
i
n
g

i
t
.

r
e
t
u
r
n
s
.
a
p
p
e
n
d
(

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
P
a
r
t
(

t
o
o
l
_
n
a
m
e
=
g
e
t
a
t
t
r
(
c
a
l
l
,

"
t
o
o
l
_
n
a
m
e
"
,

"
t
o
o
l
"
)
,

c
o
n
t
e
n
t
=
(

"
[
b
e
r
g
]

T
O
O
L

R
E
S
U
L
T

L
O
S
T

-

t
h
e

p
r
e
v
i
o
u
s

t
u
r
n

w
a
s

"

"
i
n
t
e
r
r
u
p
t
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
i
s

c
a
l
l

r
e
t
u
r
n
e
d
,

s
o

i
t
s

o
u
t
p
u
t

"

"
w
a
s

n
e
v
e
r

r
e
c
o
r
d
e
d
.

I
t
s

r
e
s
u
l
t

i
s

U
N
K
N
O
W
N

a
n
d

t
h
e

w
o
r
k

"

"
i
t

p
e
r
f
o
r
m
e
d

i
s

U
N
V
E
R
I
F
I
E
D
:

d
o

N
O
T

a
s
s
u
m
e

t
h
i
s

c
a
l
l

"

"
s
u
c
c
e
e
d
e
d
,

a
n
d

d
o

N
O
T

r
e
p
o
r
t

i
t

a
s

d
o
n
e
.

R
e
-
r
u
n

t
h
e

"

"
c
a
l
l

(
o
r

t
h
e

w
o
r
k

i
t

s
t
o
o
d

f
o
r
)

a
n
d

c
o
n
f
i
r
m

t
h
e

"

"
o
u
t
c
o
m
e

b
e
f
o
r
e

t
e
l
l
i
n
g

t
h
e

u
s
e
r

a
n
y
t
h
i
n
g

a
b
o
u
t

i
t
.
"

)
,

t
o
o
l
_
c
a
l
l
_
i
d
=
c
a
l
l
_
i
d
,

)

)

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
.
m
e
s
s
a
g
e
s

=

[
*
m
e
s
s
a
g
e
s
,

M
o
d
e
l
R
e
q
u
e
s
t
(
p
a
r
t
s
=
[
*
r
e
t
u
r
n
s
]
)
]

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
C
l
o
s
e
d

{
}

u
n
p
r
o
c
e
s
s
e
d

t
o
o
l

c
a
l
l
(
s
)

o
n

s
e
s
s
i
o
n

{
}

(
{
}

w
i
t
h
o
u
t

a

"

"
r
e
c
o
r
d
e
d

r
e
s
u
l
t
)
"
,

l
e
n
(
r
e
t
u
r
n
s
)
,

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
.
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
_
i
d
,

l
e
n
(
u
n
v
e
r
i
f
i
e
d
)
,

)

r
e
t
u
r
n

u
n
v
e
r
i
f
i
e
d

d
e
f

_
u
n
b
o
u
n
d
e
d
_
u
s
a
g
e
(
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
N
o

r
e
q
u
e
s
t

l
i
m
i
t

f
o
r

a

t
u
r
n

-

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

w
h
o
l
e

h
i
s
t
o
r
y

c
o
u
n
t
s
.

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
'
s

d
e
f
a
u
l
t

i
s

`
`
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
m
i
t
=
5
0
`
`
,

a
n
d

b
e
r
g

c
a
r
r
i
e
s

u
s
a
g
e

C
U
M
U
L
A
T
I
V
E
L
Y

o
n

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

(
i
t

i
s

w
h
a
t

a

r
e
s
u
m
e
d

t
u
r
n

r
e
p
o
r
t
s

f
r
o
m
)
,

s
o

t
h
a
t

d
e
f
a
u
l
t

i
s

n
o
t

"
5
0

c
a
l
l
s

t
h
i
s

t
u
r
n
"

-

i
t

i
s

"
5
0

c
a
l
l
s

E
V
E
R
,

a
n
d

t
h
e
n

t
h
i
s

s
e
s
s
i
o
n

i
s

d
e
a
d
"
.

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

h
a
s

d
o
n
e

r
e
a
l

w
o
r
k

d
i
e
s

w
i
t
h

"
T
h
e

n
e
x
t

r
e
q
u
e
s
t

w
o
u
l
d

e
x
c
e
e
d

t
h
e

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
m
i
t

o
f

5
0
"

a
n
d

e
v
e
r
y

l
a
t
e
r

s
e
n
d

i
n

i
t

f
a
i
l
s

t
h
e

s
a
m
e

w
a
y
,

p
e
r
m
a
n
e
n
t
l
y
.

T
h
e
r
e

i
s

n
o

m
o
d
e
l

e
r
r
o
r

t
o

f
i
x

a
n
d

n
o
t
h
i
n
g

t
h
e

u
s
e
r

c
a
n

d
o

b
u
t

s
t
a
r
t

o
v
e
r
,

w
h
i
c
h

i
s

a

s
e
s
s
i
o
n

d
e
l
e
t
e
d

f
o
r

a
r
i
t
h
m
e
t
i
c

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

f
o
r

a

r
e
a
s
o
n
.

A

l
i
m
i
t

t
h
a
t

k
i
l
l
s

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

i
s

w
o
r
s
e

t
h
a
n

n
o

l
i
m
i
t
:

t
h
e

r
u
n
a
w
a
y

a
n
d

w
a
l
l
-
c
l
o
c
k

g
u
a
r
d
s

a
r
e

w
h
a
t

b
o
u
n
d

a

l
o
o
p
,

a
n
d

t
h
e

u
s
e
r

h
o
l
d
i
n
g

S
t
o
p

i
s

w
h
a
t

b
o
u
n
d
s

e
v
e
r
y
t
h
i
n
g

e
l
s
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

`
`
U
s
a
g
e
L
i
m
i
t
s
`
`

w
i
t
h

n
o

r
e
q
u
e
s
t

c
a
p
.

"
"
"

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
.
u
s
a
g
e

i
m
p
o
r
t

U
s
a
g
e
L
i
m
i
t
s

r
e
t
u
r
n

U
s
a
g
e
L
i
m
i
t
s
(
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
m
i
t
=
N
o
n
e
)

d
e
f

_
d
e
s
c
r
i
b
e
_
m
o
d
e
l
(
m
o
d
e
l
_
i
d
:

s
t
r
)

-
>

s
t
r
:

"
"
"
N
a
m
e

t
h
e

m
o
d
e
l

a

t
u
r
n

r
a
n

o
n
,

w
i
t
h

w
h
e
r
e

i
t
s

e
n
d
p
o
i
n
t

i
s
.

A

b
a
r
e

"
C
o
n
n
e
c
t
i
o
n

e
r
r
o
r
.
"

t
e
l
l
s

t
h
e

u
s
e
r

n
o
t
h
i
n
g

t
h
e
y

c
a
n

a
c
t

o
n
.

T
h
e

q
u
e
s
t
i
o
n
s

t
h
a
t

m
a
t
t
e
r

a
r
e

w
h
i
c
h

m
o
d
e
l
,

u
n
d
e
r

w
h
i
c
h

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
t

w
h
i
c
h

U
R
L

—

a
n
d

e
a
c
h

o
f

t
h
o
s
e

f
a
i
l
s

d
i
f
f
e
r
e
n
t
l
y
:

a
n

u
n
s
e
t

e
n
v

v
a
r

l
e
a
v
e
s

t
h
e

l
i
t
e
r
a
l

`
`
{
e
n
v
:
V
A
R
}
`
`

a
s

t
h
e

U
R
L
,

a

t
y
p
o

n
a
m
e
s

a

p
r
o
v
i
d
e
r

t
h
a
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
,

a

l
o
c
a
l

m
o
d
e
l

t
h
a
t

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
.

T
h
e

d
e
t
a
i
l

n
a
m
e
s

a
l
l

t
h
r
e
e

s
o

t
h
e

a
n
s
w
e
r

d
o
e
s

n
o
t

h
a
v
e

t
o

b
e

g
u
e
s
s
e
d

f
r
o
m

a

l
o
g

n
o
b
o
d
y

c
a
n

o
p
e
n
.

:
p
a
r
a
m

m
o
d
e
l
_
i
d
:

T
h
e

m
o
d
e
l

i
d

t
h
i
s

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
d
,

o
r

"
"

f
o
r

n
o
n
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

A

s
h
o
r
t

h
u
m
a
n
-
r
e
a
d
a
b
l
e

c
l
a
u
s
e
,

o
r

"
"

w
h
e
n

n
o
t
h
i
n
g

r
e
s
o
l
v
e
d
.

"
"
"

i
f

n
o
t

m
o
d
e
l
_
i
d
:

r
e
t
u
r
n

"
"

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
m
o
d
e
l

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
m
o
d
e
l
(
m
o
d
e
l
_
i
d
)

b
a
s
e
_
u
r
l

=

s
t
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
.
g
e
t
(
"
b
a
s
e
_
u
r
l
"
)

o
r

"
"
)

#

A
n

u
n
r
e
s
o
l
v
e
d

p
l
a
c
e
h
o
l
d
e
r

i
s

i
t
s

o
w
n

f
a
i
l
u
r
e

a
n
d

r
e
a
d
s

a
s

o
n
e
:

#

t
h
e

e
n
d
p
o
i
n
t

w
a
s

n
e
v
e
r

s
u
b
s
t
i
t
u
t
e
d
,

u
s
u
a
l
l
y

a
n

u
n
s
e
t

e
n
v

v
a
r

#

o
r

a

c
o
n
f
i
g

t
y
p
o

i
n

t
h
e

$
{
e
n
v
:
V
A
R
}

s
y
n
t
a
x
.

s
u
s
p
i
c
i
o
u
s

=

"
{
e
n
v
:
"

i
n

b
a
s
e
_
u
r
l

o
r

n
o
t

b
a
s
e
_
u
r
l

l
o
c
a
t
i
o
n

=

f
"

a
t

{
b
a
s
e
_
u
r
l
}
"

i
f

b
a
s
e
_
u
r
l

e
l
s
e

"
"

i
f

s
u
s
p
i
c
i
o
u
s
:

l
o
c
a
t
i
o
n

+
=

(

"

<
-

t
h
i
s

i
s

a
n

U
N
R
E
S
O
L
V
E
D

p
l
a
c
e
h
o
l
d
e
r
,

n
o
t

a
n

e
n
d
p
o
i
n
t
:

"

"
c
h
e
c
k

t
h
e

$
{
e
n
v
:
V
A
R
}

s
p
e
l
l
i
n
g

a
n
d

t
h
a
t

t
h
e

v
a
r
i
a
b
l
e

i
s

s
e
t
"

)

r
e
t
u
r
n

f
'
m
o
d
e
l

"
{
m
o
d
e
l
_
i
d
}
"

v
i
a

p
r
o
v
i
d
e
r

"
{
r
e
s
o
l
v
e
d
.
g
e
t
(
"
_
p
r
o
v
i
d
e
r
"
)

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
.
g
e
t
(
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
)

o
r

"
o
p
e
n
a
i
"
}
"
{
l
o
c
a
t
i
o
n
}
'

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

n
a
m
i
n
g

o
n
l
y

#

A
n

u
n
r
e
s
o
l
v
a
b
l
e

m
o
d
e
l

i
s

t
h
e

m
o
s
t

u
s
e
f
u
l

f
a
i
l
u
r
e

o
f

a
l
l
:

i
t

#

m
e
a
n
s

n
o

p
r
o
v
i
d
e
r

d
e
c
l
a
r
e
s

t
h
i
s

i
d
.

r
e
t
u
r
n

(

f
'
m
o
d
e
l

"
{
m
o
d
e
l
_
i
d
}
"

(
n
o
t

r
e
s
o
l
v
a
b
l
e
:

{
t
y
p
e
(
e
x
c
)
.
_
_
n
a
m
e
_
_
}
:

{
e
x
c
}
)
'

)

d
e
f

_
f
a
i
l
u
r
e
_
d
e
t
a
i
l
(
e
x
c
:

E
x
c
e
p
t
i
o
n
,

m
o
d
e
l
_
i
d
:

s
t
r
,

s
e
s
s
i
o
n
_
i
d
:

s
t
r
)

-
>

s
t
r
:

"
"
"
A

f
a
i
l
u
r
e

a

d
e
v
e
l
o
p
e
r

c
a
n

a
c
t

o
n
,

n
o
t

a

o
n
e
-
w
o
r
d

m
e
s
s
a
g
e
.

K
e
e
p
s

t
h
e

o
r
i
g
i
n
a
l

e
r
r
o
r

v
e
r
b
a
t
i
m

—

i
t

i
s

t
h
e

p
r
i
m
a
r
y

f
a
c
t

—

a
n
d

a
p
p
e
n
d
s

w
h
a
t

w
a
s

b
e
i
n
g

a
t
t
e
m
p
t
e
d

w
h
e
n

i
t

h
a
p
p
e
n
e
d
,

s
o

t
h
e

s
a
m
e

"
C
o
n
n
e
c
t
i
o
n

e
r
r
o
r
.
"

i
s

d
i
s
t
i
n
g
u
i
s
h
a
b
l
e

f
r
o
m

"
t
h
i
s

m
o
d
e
l

i
s

n
o
t

d
e
c
l
a
r
e
d
"
,

"
t
h
i
s

e
n
d
p
o
i
n
t

i
s

u
n
s
e
t
"

a
n
d

"
t
h
e

k
e
y

w
a
s

r
e
f
u
s
e
d
"
.

A

p
r
o
v
i
d
e
r

e
r
r
o
r

a
l
s
o

n
a
m
e
s

t
h
e

R
E
T
R
I
E
S

b
e
r
g

a
l
r
e
a
d
y

s
p
e
n
t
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
a
t
,

a

t
r
a
n
s
i
e
n
t

5
0
0

e
x
h
a
u
s
t
s

i
t
s

a
t
t
e
m
p
t
s

w
i
t
h

b
a
c
k
o
f
f

a
n
d

t
h
e

u
s
e
r

f
i
n
a
l
l
y

s
e
e
s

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
'
s

o
w
n

t
e
x
t
,

w
h
i
c
h

r
e
a
d
s

a
s

o
n
e

f
a
i
l
u
r
e

-

s
o

n
o
b
o
d
y

c
a
n

t
e
l
l

"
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

h
i
c
c
u
p
e
d
"

f
r
o
m

"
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

i
s

g
o
n
e
"

w
i
t
h
o
u
t

t
i
m
i
n
g

i
t

t
h
e
m
s
e
l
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

e
x
c
:

T
h
e

e
x
c
e
p
t
i
o
n

t
h
e

p
a
s
s

r
a
i
s
e
d
.

:
p
a
r
a
m

m
o
d
e
l
_
i
d
:

T
h
e

m
o
d
e
l

t
h
e

t
u
r
n

r
a
n

o
n
.

:
p
a
r
a
m

s
e
s
s
i
o
n
_
i
d
:

T
h
e

s
e
s
s
i
o
n
,

s
o

t
h
e

f
a
i
l
u
r
e

c
a
n

b
e

f
o
u
n
d

a
g
a
i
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

T
h
e

d
e
t
a
i
l

t
o

r
e
c
o
r
d

a
n
d

t
o

s
h
o
w
.

"
"
"

r
a
w

=

s
t
r
(
e
x
c
)

o
r

t
y
p
e
(
e
x
c
)
.
_
_
n
a
m
e
_
_

d
e
s
c
r
i
b
e
d

=

_
d
e
s
c
r
i
b
e
_
m
o
d
e
l
(
m
o
d
e
l
_
i
d
)

s
c
o
p
e

=

[

p
a
r
t

f
o
r

p
a
r
t

i
n

(

d
e
s
c
r
i
b
e
d
,

f
"
s
e
s
s
i
o
n

{
s
e
s
s
i
o
n
_
i
d
}
"

i
f

s
e
s
s
i
o
n
_
i
d

e
l
s
e

"
"
,

_
r
e
t
r
y
_
n
o
t
e
(
e
x
c
)
,

f
"
{
t
y
p
e
(
e
x
c
)
.
_
_
n
a
m
e
_
_
}
"
,

)

i
f

p
a
r
t

]

r
e
t
u
r
n

f
"
{
r
a
w
}

[
{
'
;

'
.
j
o
i
n
(
s
c
o
p
e
)
}
]
"

d
e
f

_
r
e
t
r
y
_
n
o
t
e
(
e
x
c
:

E
x
c
e
p
t
i
o
n
)

-
>

s
t
r
:

"
"
"
H
o
w

m
a
n
y

r
e
t
r
i
e
s

a

p
r
o
v
i
d
e
r

e
r
r
o
r

a
l
r
e
a
d
y

c
o
n
s
u
m
e
d
,

i
f

i
t

i
s

o
n
e
.

O
n
l
y

a

m
o
d
e
l
/
t
r
a
n
s
p
o
r
t

e
r
r
o
r

i
s

r
e
t
r
i
e
d
,

a
n
d

o
n
l
y

b
e
r
g

k
n
o
w
s

h
o
w

m
a
n
y

a
t
t
e
m
p
t
s

i
t

s
p
e
n
t

-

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
'
s

o
w
n

t
e
x
t

s
a
y
s

n
o
t
h
i
n
g

a
b
o
u
t

i
t
.

:
p
a
r
a
m

e
x
c
:

T
h
e

e
x
c
e
p
t
i
o
n

t
h
e

p
a
s
s

r
a
i
s
e
d
.

:
r
e
t
u
r
n
:

A

c
l
a
u
s
e

n
a
m
i
n
g

t
h
e

a
t
t
e
m
p
t
s

a
n
d

t
h
e

b
u
d
g
e
t
,

o
r

"
"

w
h
e
n

t
h
e

e
r
r
o
r

i
s

n
o
t

o
n
e

b
e
r
g

r
e
t
r
i
e
s
.

"
"
"

i
f

n
o
t

_
i
s
_
p
r
o
v
i
d
e
r
_
e
r
r
o
r
(
e
x
c
)
:

r
e
t
u
r
n

"
"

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

_
r
e
t
r
y
_
a
t
t
e
m
p
t
s
,

_
r
e
t
r
y
_
m
a
x
_
d
e
l
a
y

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

n
a
m
i
n
g

o
n
l
y

r
e
t
u
r
n

"
"

a
t
t
e
m
p
t
s

=

_
r
e
t
r
y
_
a
t
t
e
m
p
t
s
(
)

r
e
t
u
r
n

(

f
"
r
e
t
r
i
e
d

{
a
t
t
e
m
p
t
s
}

t
i
m
e
s
,

w
a
i
t
i
n
g

u
p

t
o

{
_
r
e
t
r
y
_
m
a
x
_
d
e
l
a
y
(
)
:
.
0
f
}
s
,

"

f
"
b
e
f
o
r
e

g
i
v
i
n
g

u
p
;

r
a
i
s
e

B
E
R
G
_
A
G
E
N
T
_
R
E
T
R
Y
_
A
T
T
E
M
P
T
S

o
r

"

f
"
B
E
R
G
_
A
G
E
N
T
_
R
E
T
R
Y
_
M
A
X
_
D
E
L
A
Y

f
o
r

a

f
l
a
k
i
e
r

p
r
o
v
i
d
e
r
"

)

d
e
f

_
i
s
_
p
r
o
v
i
d
e
r
_
e
r
r
o
r
(
e
x
c
:

E
x
c
e
p
t
i
o
n
)

-
>

b
o
o
l
:

"
"
"
W
h
e
t
h
e
r

t
h
i
s

i
s

a

m
o
d
e
l
/
t
r
a
n
s
p
o
r
t

f
a
i
l
u
r
e

b
e
r
g

r
e
t
r
i
e
s
.

:
p
a
r
a
m

e
x
c
:

T
h
e

e
x
c
e
p
t
i
o
n

t
h
e

p
a
s
s

r
a
i
s
e
d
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
r
u
e

f
o
r

t
h
e

t
r
a
n
s
i
e
n
t
-
p
r
o
v
i
d
e
r

f
a
m
i
l
y
,

F
a
l
s
e

o
t
h
e
r
w
i
s
e
.

"
"
"

t
r
a
n
s
i
e
n
t

=

(

"
M
o
d
e
l
R
a
t
e
L
i
m
i
t
"
,

"
M
o
d
e
l
U
n
a
v
a
i
l
a
b
l
e
"
,

"
M
o
d
e
l
S
e
r
v
e
r
"
,

"
M
o
d
e
l
C
o
n
n
e
c
t
i
o
n
"
,

"
M
o
d
e
l
A
P
I
E
r
r
o
r
"
,

)

r
e
t
u
r
n

a
n
y
(
n
a
m
e

i
n

t
y
p
e
(
e
x
c
)
.
_
_
n
a
m
e
_
_

f
o
r

n
a
m
e

i
n

t
r
a
n
s
i
e
n
t
)

c
l
a
s
s

L
i
v
e
R
u
n
:

"
"
"
O
n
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

l
i
v
e

t
u
r
n
:

s
t
a
r
t
,

a
n
s
w
e
r
,

s
t
e
e
r
,

c
a
n
c
e
l
,

f
o
l
l
o
w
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

s
e
s
s
i
o
n
_
i
d
:

s
t
r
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
B
i
n
d

t
h
e

r
u
n

t
o

i
t
s

s
e
s
s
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

s
e
s
s
i
o
n
_
i
d
:

T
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

i
d
,

w
h
i
c
h

i
s

t
h
e

r
u
n
'
s

a
d
d
r
e
s
s

f
o
r

e
v
e
r
y

l
a
t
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

"
"
"

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d

=

s
e
s
s
i
o
n
_
i
d

#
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

t
u
r
n
'
s

f
i
l
e

t
o
o
l
s

a
n
d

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
s

b
i
n
d

t
o
.

s
e
l
f
.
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

=

"
.
"

#
:

T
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

t
h
i
s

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
,

c
a
r
r
y
i
n
g

u
s
a
g
e

a
n
d

t
h
e

#
:

c
a
l
l
s

i
t

i
s

p
a
r
k
e
d

o
n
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

r
e
s
u
m
e
s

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

l
o
s
e
s
.

s
e
l
f
.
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
:

A
n
y

=

N
o
n
e

#
:

T
h
e

r
u
n
'
s

d
e
p
e
n
d
e
n
c
i
e
s
.

`
`
c
h
a
t
_
m
o
d
e
l
`
`

o
n

t
h
e
m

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

a
g
e
n
t
'
s

`
`
S
e
l
e
c
t
M
o
d
e
l
`
`

a
n
s
w
e
r
s

w
i
t
h
,

s
o

t
h
e

m
o
d
e
l

t
h
i
s

#
:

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

r
e
c
o
r
d
e
d

i
s

r
e
a
d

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

s
t
e
p

a
n
d

a

c
h
a
n
g
e

#
:

m
a
d
e

m
i
d
-
r
u
n

t
a
k
e
s

e
f
f
e
c
t

o
n

t
h
e

n
e
x
t

o
n
e
.

s
e
l
f
.
d
e
p
s
:

A
n
y

=

N
o
n
e

s
e
l
f
.
t
a
s
k
:

a
s
y
n
c
i
o
.
T
a
s
k
[
N
o
n
e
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

#
:

E
v
e
r
y

n
a
t
i
v
e

e
v
e
n
t

t
h
i
s

t
u
r
n

p
r
o
d
u
c
e
d
,

i
n

o
r
d
e
r
.

A

l
a
t
e

#
:

s
u
b
s
c
r
i
b
e
r

r
e
p
l
a
y
s

i
t
,

t
h
e
n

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

q
u
e
u
e
.

s
e
l
f
.
e
v
e
n
t
s
:

l
i
s
t
[
A
n
y
]

=

[
]

s
e
l
f
.
_
q
u
e
u
e
:

a
s
y
n
c
i
o
.
Q
u
e
u
e
[
A
n
y
]

=

a
s
y
n
c
i
o
.
Q
u
e
u
e
(
)

s
e
l
f
.
_
d
o
n
e

=

a
s
y
n
c
i
o
.
E
v
e
n
t
(
)

#
:

D
e
c
i
s
i
o
n
s

t
h
e

r
u
n

i
s

p
a
r
k
e
d

o
n
:

{
t
o
o
l
_
c
a
l
l
_
i
d
:

{
.
.
.
}
}
.

s
e
l
f
.
p
e
n
d
i
n
g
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

=

{
}

s
e
l
f
.
r
e
s
u
m
e
d

=

a
s
y
n
c
i
o
.
E
v
e
n
t
(
)

#
:

T
h
e

l
o
g
i
c
a
l

a
g
e
n
t

n
a
m
e

t
h
e

r
e
c
o
r
d
i
n
g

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

i
s

b
u
i
l
t

f
o
r
,

#
:

s
e
t

w
h
e
n

a

p
a
s
s

s
t
a
r
t
s
.

E
m
p
t
y

u
n
t
i
l

t
h
e
n
.

s
e
l
f
.
a
g
e
n
t
_
n
a
m
e

=

"
"

s
e
l
f
.
s
t
a
t
e

=

"
i
d
l
e
"

s
e
l
f
.
d
e
t
a
i
l

=

"
"

s
e
l
f
.
o
u
t
c
o
m
e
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

s
e
l
f
.
c
a
n
c
e
l
l
e
d

=

F
a
l
s
e

#
:

H
i
s
t
o
r
y

t
h
e

l
a
s
t

p
a
s
s

b
u
i
l
t
,

f
e
d

t
o

t
h
e

n
e
x
t

p
a
s
s
.

T
h
i
s

i
s

t
h
e

#
:

v
i
e
w

t
h
e

M
O
D
E
L

s
e
e
s
:

a
f
t
e
r

a

c
o
m
p
a
c
t
i
o
n

i
t

i
s

t
h
e

c
o
m
p
a
c
t
e
d

#
:

v
i
e
w
,

N
O
T

t
h
e

r
e
c
o
r
d
e
d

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
.

s
e
l
f
.
h
i
s
t
o
r
y
:

l
i
s
t
[
A
n
y
]

=

[
]

#
:

T
h
e

r
e
c
o
r
d
e
d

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
:

e
v
e
r
y

o
r
i
g
i
n
a
l

m
e
s
s
a
g
e

p
l
u
s

e
v
e
r
y

#
:

m
e
s
s
a
g
e

t
h
e

r
u
n
s

h
a
v
e

a
d
d
e
d

s
i
n
c
e
.

C
o
m
p
a
c
t
i
o
n

n
e
v
e
r

r
e
w
r
i
t
e
s

#
:

t
h
i
s
;

i
t

i
s

w
h
a
t

t
h
e

r
e
c
o
r
d

a
n
d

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

a
r
e

p
e
r
s
i
s
t
e
d

f
r
o
m
.

s
e
l
f
.
_
f
u
l
l
_
h
i
s
t
o
r
y
:

l
i
s
t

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

#
:

W
h
e
t
h
e
r

t
h
e

s
t
o
r
e
d

w
o
r
k
i
n
g

v
i
e
w

h
a
s

b
e
e
n

a
p
p
l
i
e
d

t
o

t
h
i
s

r
u
n
'
s

#
:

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

(
o
r

r
u
l
e
d

o
u
t

f
o
r

t
h
i
s

l
e
g

o
f

i
t
)
.

G
u
a
r
d
s

a

#
:

r
e
s
u
m
e

i
n

t
h
e

s
a
m
e

p
r
o
c
e
s
s

f
r
o
m

a
p
p
l
y
i
n
g

t
h
e

v
i
e
w

t
w
i
c
e
.

s
e
l
f
.
_
w
o
r
k
i
n
g
_
v
i
e
w
_
a
p
p
l
i
e
d
:

b
o
o
l

=

F
a
l
s
e

#
:

M
e
s
s
a
g
e
s

t
h
e

u
s
e
r

s
e
n
t

m
i
d
-
t
u
r
n
;

t
h
e

n
e
x
t

p
a
s
s

r
e
a
d
s

t
h
e
m
.

s
e
l
f
.
_
s
t
e
e
r
s
:

l
i
s
t
[
s
t
r
]

=

[
]

#
:

S
t
e
e
r
s

a
l
r
e
a
d
y

w
r
i
t
t
e
n

i
n
t
o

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

r
e
c
o
r
d

a
t

s
e
n
d

#
:

t
i
m
e

(
s
e
e

c
h
a
t
.
p
y
'
s

s
t
e
e
r

p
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
)
,

s
o

t
h
e

b
o
u
n
d
a
r
y

#
:

d
r
a
i
n

d
o
e
s

n
o
t

p
r
o
m
p
t

t
h
e
m

a

s
e
c
o
n
d

t
i
m
e
.

s
e
l
f
.
_
p
e
r
s
i
s
t
e
d
_
s
t
e
e
r
s
:

l
i
s
t
[
s
t
r
]

=

[
]

#
:

T
h
e

l
i
v
e

A
g
e
n
t
R
u
n
,

s
o

a

s
t
e
e
r

r
e
a
c
h
e
s

i
t

m
i
d
-
t
u
r
n
.

s
e
l
f
.
_
a
c
t
i
v
e
_
r
u
n
:

A
n
y

=

N
o
n
e

#
:

T
h
e

d
e
c
i
s
i
o
n
s

a

r
e
s
u
m
e

j
u
s
t

t
o
o
k
,

k
e
p
t

u
n
t
i
l

t
h
e

p
a
s
s

r
u
n
s
.

s
e
l
f
.
_
a
n
s
w
e
r
s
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

=

{
}

#
:

P
e
e
r
s

t
h
i
s

r
u
n

i
s

p
a
r
k
e
d

i
n
s
i
d
e
,

k
e
y
e
d

b
y

t
h
e

p
a
r
e
n
t
'
s

#
:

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

c
a
l
l

i
d
.

E
m
p
t
y

u
n
l
e
s
s

t
h
e

l
i
b
r
a
r
y

c
a
r
r
i
e
d

a

p
e
e
r
'
s

#
:

o
w
n

p
a
r
k

u
p

i
n
t
o

t
h
i
s

r
u
n

(
s
e
e

`
`
_
a
d
o
p
t
_
d
e
f
e
r
r
e
d
_
p
e
e
r
s
`
`
)
.

s
e
l
f
.
_
p
a
r
k
e
d
_
p
e
e
r
s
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

=

{
}

#
:

T
h
e

p
a
r
e
n
t
'
s

o
w
n

p
e
n
d
i
n
g

c
a
l
l
s

t
h
a
t

n
o

p
a
r
k
e
d

p
e
e
r

c
l
a
i
m
s
.

s
e
l
f
.
_
p
a
r
k
e
d
_
r
e
s
t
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

=

{
}

#
:

O
u
t
p
u
t
s

o
f

p
e
e
r
s

t
h
a
t

f
i
n
i
s
h
e
d

b
e
f
o
r
e

a

d
u
r
a
b
l
e

r
e
s
u
m
e
:

m
e
r
g
e
d

#
:

i
n
t
o

t
h
e

p
a
r
e
n
t
'
s

d
e
f
e
r
r
e
d

r
e
s
u
l
t
s

a
l
o
n
g
s
i
d
e

l
i
v
e
-
d
r
i
v
e
n

o
n
e
s
.

s
e
l
f
.
_
p
r
e
d
e
l
i
v
e
r
e
d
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

#
:

W
h
i
c
h

r
e
a
d
e
r

o
w
n
s

t
h
i
s

r
u
n
'
s

f
e
e
d
;

o
n
e

r
u
n

h
a
s

o
n
e

f
e
e
d
.

s
e
l
f
.
_
f
e
e
d
_
o
w
n
e
r
:

b
o
o
l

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

#
:

T
h
e

r
u
n
n
i
n
g

s
t
o
r
e

w
r
i
t
e
,

k
e
p
t

s
o

i
t

i
s

n
o
t

c
o
l
l
e
c
t
e
d

m
i
d
-
f
l
i
g
h
t
.

s
e
l
f
.
_
p
e
r
s
i
s
t
_
t
a
s
k
:

A
n
y

=

N
o
n
e

#
:

T
h
e

r
u
n
n
i
n
g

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

r
e
s
e
t
,

k
e
p
t

s
o

i
t

i
s

n
o
t

c
o
l
l
e
c
t
e
d
.

s
e
l
f
.
_
g
u
a
r
d
_
r
e
s
e
t
_
t
a
s
k
:

A
n
y

=

N
o
n
e

#

-
-

l
i
f
e
c
y
c
l
e

-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-

d
e
f

s
t
a
r
t
(

s
e
l
f
,

*
,

a
g
e
n
t
:

A
n
y
,

p
r
o
m
p
t
:

s
t
r
,

m
o
d
e
l
_
i
d
:

s
t
r

=

"
"
,

h
i
s
t
o
r
y
:

A
n
y

=

N
o
n
e
,

a
g
e
n
t
_
n
a
m
e
:

s
t
r

=

"
"
,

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
u
n

o
n
e

t
u
r
n

i
n

t
h
e

b
a
c
k
g
r
o
u
n
d
.

:
p
a
r
a
m

a
g
e
n
t
:

T
h
e

b
u
i
l
t

a
g
e
n
t
.

I
t

c
a
r
r
i
e
s

n
o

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
:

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

i
s

s
u
p
p
l
i
e
d

p
e
r

p
a
s
s

f
r
o
m

`
a
g
e
n
t
_
n
a
m
e
`
,

b
e
c
a
u
s
e

a

c
a
c
h
e
d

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

h
a
n
d

t
h
e

s
e
c
o
n
d

p
a
s
s

t
h
e

f
i
r
s
t

p
a
s
s
'
s

o
b
s
e
r
v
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
r
o
m
p
t
:

T
h
e

u
s
e
r
'
s

m
e
s
s
a
g
e
.

:
p
a
r
a
m

m
o
d
e
l
_
i
d
:

R
e
c
o
r
d
e
d

w
i
t
h

t
h
e

o
u
t
c
o
m
e
.

:
p
a
r
a
m

h
i
s
t
o
r
y
:

M
e
s
s
a
g
e
s

t
h
i
s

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

f
r
o
m
.

:
p
a
r
a
m

a
g
e
n
t
_
n
a
m
e
:

T
h
e

l
o
g
i
c
a
l

n
a
m
e

r
e
c
o
r
d
e
d

o
n

t
h
e

r
u
n
'
s

s
t
e
p
s
.

"
"
"

s
e
l
f
.
s
t
a
t
e

=

"
r
u
n
n
i
n
g
"

s
e
l
f
.
a
g
e
n
t
_
n
a
m
e

=

a
g
e
n
t
_
n
a
m
e

#

A

f
r
e
s
h

t
u
r
n

i
s

t
h
e

u
s
e
r

p
r
e
s
e
n
t
:

t
h
e

u
n
a
t
t
e
n
d
e
d

s
t
r
e
t
c
h

e
n
d
s
.

s
e
l
f
.
_
r
e
s
e
t
_
g
u
a
r
d
_
p
r
o
g
r
e
s
s
(
)

s
e
l
f
.
t
a
s
k

=

a
s
y
n
c
i
o
.
c
r
e
a
t
e
_
t
a
s
k
(

s
e
l
f
.
_
r
u
n
(
a
g
e
n
t
,

p
r
o
m
p
t
,

m
o
d
e
l
_
i
d
,

h
i
s
t
o
r
y
)

)

d
e
f

_
r
e
s
e
t
_
g
u
a
r
d
_
p
r
o
g
r
e
s
s
(
s
e
l
f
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
C
l
e
a
r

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

u
n
a
t
t
e
n
d
e
d

s
t
r
e
t
c
h

(
f
i
r
e
-
a
n
d
-
f
o
r
g
e
t
)
.

T
h
e

w
r
i
t
e

r
a
c
e
s

n
o
t
h
i
n
g

l
o
a
d
-
b
e
a
r
i
n
g
:

a

b
u
m
p

l
a
n
d
i
n
g

e
i
t
h
e
r

s
i
d
e

o
f

i
t

o
n
l
y

s
h
i
f
t
s

t
h
e

n
e
x
t

g
u
a
r
d

t
h
r
e
s
h
o
l
d

b
y

o
n
e

c
a
l
l
.

:
r
e
t
u
r
n
:

N
o
n
e
.

"
"
"

i
f

n
o
t

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
:

r
e
t
u
r
n

a
s
y
n
c

d
e
f

_
r
e
s
e
t
(
)

-
>

N
o
n
e
:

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

g
u
a
r
d
_
p
r
o
g
r
e
s
s

a
w
a
i
t

g
u
a
r
d
_
p
r
o
g
r
e
s
s
.
r
e
s
e
t
(
s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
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
;

t
h
e

g
u
a
r
d

r
e
-
d
e
r
i
v
e
s

f
r
o
m

t
h
e

c
o
u
n
t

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
g
u
a
r
d

r
e
s
e
t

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

s
e
l
f
.
_
g
u
a
r
d
_
r
e
s
e
t
_
t
a
s
k

=

a
s
y
n
c
i
o
.
c
r
e
a
t
e
_
t
a
s
k
(
_
r
e
s
e
t
(
)
)

d
e
f

r
e
s
u
m
e
(

s
e
l
f
,

*
,

a
g
e
n
t
:

A
n
y
,

m
o
d
e
l
_
i
d
:

s
t
r

=

"
"
,

d
e
f
e
r
r
e
d
:

A
n
y
,

a
g
e
n
t
_
n
a
m
e
:

s
t
r

=

"
"
,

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
C
o
n
t
i
n
u
e

a

p
a
r
k
e
d

t
u
r
n

f
r
o
m

t
h
e

d
e
c
i
s
i
o
n
s

t
h
e

u
s
e
r

j
u
s
t

m
a
d
e
.

F
o
r

a

r
u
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

n
o

l
o
n
g
e
r

h
o
l
d
s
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

c
a
r
r
i
e
s

t
h
e

c
a
l
l
s

i
t

w
a
s

p
a
r
k
e
d

o
n
,

a
n
d

t
h
e

a
n
s
w
e
r
s

r
e
s
u
m
e

i
t

—

t
h
e

s
a
m
e

p
a
s
s

a

l
i
v
e

r
u
n

w
o
u
l
d

h
a
v
e

t
a
k
e
n
,

s
t
a
r
t
e
d

f
r
o
m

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

h
a
l
f
.

:
p
a
r
a
m

a
g
e
n
t
:

T
h
e

b
u
i
l
t

a
g
e
n
t
.

C
a
r
r
i
e
s

n
o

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
;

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

i
s

s
u
p
p
l
i
e
d

p
e
r

p
a
s
s

f
r
o
m

`
a
g
e
n
t
_
n
a
m
e
`
.

:
p
a
r
a
m

m
o
d
e
l
_
i
d
:

R
e
c
o
r
d
e
d

w
i
t
h

t
h
e

o
u
t
c
o
m
e
.

:
p
a
r
a
m

d
e
f
e
r
r
e
d
:

`
`
D
e
f
e
r
r
e
d
T
o
o
l
R
e
s
u
l
t
s
`
`

f
o
r

t
h
e

p
a
r
k
e
d

c
a
l
l
s
.

:
p
a
r
a
m

a
g
e
n
t
_
n
a
m
e
:

T
h
e

l
o
g
i
c
a
l

n
a
m
e

r
e
c
o
r
d
e
d

o
n

t
h
e

r
u
n
'
s

s
t
e
p
s
.

"
"
"

s
e
l
f
.
p
e
n
d
i
n
g

=

{
}

s
e
l
f
.
_
a
n
s
w
e
r
s

=

{
}

s
e
l
f
.
r
e
s
u
m
e
d
.
s
e
t
(
)

s
e
l
f
.
s
t
a
t
e

=

"
r
u
n
n
i
n
g
"

s
e
l
f
.
a
g
e
n
t
_
n
a
m
e

=

a
g
e
n
t
_
n
a
m
e

s
e
l
f
.
t
a
s
k

=

a
s
y
n
c
i
o
.
c
r
e
a
t
e
_
t
a
s
k
(
s
e
l
f
.
_
r
e
s
u
m
e
(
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
_
i
d
,

d
e
f
e
r
r
e
d
)
)

d
e
f

r
e
s
u
m
e
_
f
r
o
m
_
p
a
r
k
(

s
e
l
f
,

*
,

a
g
e
n
t
:

A
n
y
,

m
o
d
e
l
_
i
d
:

s
t
r
,

a
g
e
n
t
_
n
a
m
e
:

s
t
r
,

p
e
e
r
s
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
t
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

p
r
e
d
e
l
i
v
e
r
e
d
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
,

a
n
s
w
e
r
s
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

)

-
>

b
o
o
l
:

"
"
"
S
t
a
g
e

a

p
a
r
k

r
e
c
o
v
e
r
e
d

f
r
o
m

t
h
e

r
e
c
o
r
d
s
,

t
h
e
n

t
a
k
e

t
h
e

a
n
s
w
e
r
s
.

T
h
e

p
a
r
k

i
s

t
h
e

p
a
r
e
n
t
'
s

d
e
f
e
r
r
e
d

c
a
l
l

(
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

i
n
c
l
u
d
e
d
)
;

a

p
a
r
k
e
d

p
e
e
r
'
s

o
w
n

c
a
l
l
s

r
e
p
l
a
c
e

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

c
a
r
d
,

e
x
a
c
t
l
y

a
s

t
h
e
y

d
o

l
i
v
e
.

E
v
e
r
y
t
h
i
n
g

a

l
i
v
e

p
a
r
k

c
a
r
r
i
e
s

—

t
h
e

p
e
e
r

h
a
n
d
l
e
s
,

t
h
e

u
n
c
l
a
i
m
e
d

p
a
r
e
n
t

c
a
l
l
s
,

t
h
e

d
e
l
i
v
e
r
e
d
-
o
n
-
a
r
r
i
v
a
l

r
e
t
u
r
n
s

—

i
s

s
t
a
g
e
d

h
e
r
e
,

s
o

t
h
e

r
e
s
t

o
f

t
h
e

r
e
s
u
m
e

f
l
o
w
s

t
h
r
o
u
g
h

t
h
e

s
a
m
e

m
a
c
h
i
n
e
r
y

a

l
i
v
e

r
u
n

u
s
e
s
:

a

r
e
-
p
a
r
k
e
d

p
e
e
r

s
i
m
p
l
y

w
a
i
t
s

f
o
r

t
h
e

n
e
x
t

r
o
u
n
d

o
f

a
n
s
w
e
r
s
.

:
p
a
r
a
m

a
g
e
n
t
:

T
h
e

r
e
b
u
i
l
t

a
g
e
n
t

f
o
r

t
h
e

p
a
r
e
n
t

p
a
s
s
.

:
p
a
r
a
m

m
o
d
e
l
_
i
d
:

R
e
c
o
r
d
e
d

w
i
t
h

t
h
e

o
u
t
c
o
m
e
.

:
p
a
r
a
m

a
g
e
n
t
_
n
a
m
e
:

T
h
e

l
o
g
i
c
a
l

n
a
m
e

r
e
c
o
r
d
e
d

o
n

t
h
e

p
a
s
s
'
s

s
t
e
p
s
.

:
p
a
r
a
m

p
e
e
r
s
:

`
`
{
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

c
a
l
l

i
d
:

p
a
r
k
e
d

p
e
e
r

b
o
o
k
k
e
e
p
i
n
g
}
`
`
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
t
:

T
h
e

p
a
r
e
n
t
'
s

o
w
n

p
a
r
k
e
d

c
a
l
l
s

n
o

p
e
e
r

c
l
a
i
m
s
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
d
e
l
i
v
e
r
e
d
:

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
s

f
o
r

p
e
e
r
s

t
h
a
t

f
i
n
i
s
h
e
d

b
e
f
o
r
e

a

r
e
s
t
a
r
t
,

k
e
y
e
d

b
y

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

c
a
l
l

i
d
.

:
p
a
r
a
m

a
n
s
w
e
r
s
:

T
h
e

u
s
e
r
'
s

a
n
s
w
e
r
s
,

k
e
y
e
d

b
y

c
a
l
l

i
d
.

:
r
e
t
u
r
n
:

W
h
e
t
h
e
r

t
h
e

a
n
s
w
e
r
s

w
e
r
e

t
a
k
e
n
;

t
h
e

r
u
n

i
s

l
e
f
t

u
n
s
t
a
g
e
d

a
n
d

u
n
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

o
t
h
e
r
w
i
s
e
,

s
o

t
h
e

c
a
l
l
e
r

c
a
n

d
r
o
p

i
t

w
h
o
l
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
p
a
r
k
e
d
_
p
e
e
r
s

=

d
i
c
t
(
p
e
e
r
s
)

s
e
l
f
.
_
p
a
r
k
e
d
_
r
e
s
t

=

d
i
c
t
(
r
e
s
t
)

s
e
l
f
.
_
p
r
e
d
e
l
i
v
e
r
e
d

=

d
i
c
t
(
p
r
e
d
e
l
i
v
e
r
e
d
)

s
e
l
f
.
s
t
a
t
e

=

"
w
a
i
t
i
n
g
"

s
e
l
f
.
p
e
n
d
i
n
g

=

_
p
a
r
k
_
p
e
n
d
i
n
g
(
s
e
l
f
)

i
f

s
e
l
f
.
p
e
n
d
i
n
g
:

i
f

n
o
t

s
e
l
f
.
a
n
s
w
e
r
(
a
n
s
w
e
r
s
)
:

#

A
n
s
w
e
r
s

i
n
c
o
m
p
l
e
t
e
:

d
r
o
p

t
h
e

s
t
a
g
e
d

s
t
a
t
e

u
n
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
n
d

#

u
n
t
o
u
c
h
e
d
;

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

r
e
c
o
r
d

s
t
i
l
l

s
a
y
s

p
a
r
k
e
d
,

s
o

t
h
e

#

n
e
x
t

a
t
t
e
m
p
t

r
e
b
u
i
l
d
s

f
r
o
m

i
t
.

s
e
l
f
.
_
p
a
r
k
e
d
_
p
e
e
r
s

=

{
}

s
e
l
f
.
_
p
a
r
k
e
d
_
r
e
s
t

=

{
}

s
e
l
f
.
_
p
r
e
d
e
l
i
v
e
r
e
d

=

{
}

s
e
l
f
.
p
e
n
d
i
n
g

=

{
}

s
e
l
f
.
s
t
a
t
e

=

"
f
a
i
l
e
d
"

r
e
t
u
r
n

F
a
l
s
e

e
l
s
e
:

#

E
v
e
r
y
t
h
i
n
g

t
h
e

p
a
r
e
n
t

w
a
s

p
a
r
k
e
d

o
n

i
s

p
r
e
d
e
l
i
v
e
r
e
d

o
r

h
a
s

#

n
o

d
e
c
i
s
i
o
n

l
e
f
t
:

d
r
i
v
e

t
h
e

d
e
l
i
v
e
r
y

s
t
r
a
i
g
h
t

a
w
a
y
.

s
e
l
f
.
_
a
n
s
w
e
r
s

=

{
}

s
e
l
f
.
r
e
s
u
m
e
d
.
s
e
t
(
)

s
e
l
f
.
a
g
e
n
t
_
n
a
m
e

=

a
g
e
n
t
_
n
a
m
e

r
e
g
i
s
t
e
r
(
s
e
l
f
)

s
e
l
f
.
t
a
s
k

=

a
s
y
n
c
i
o
.
c
r
e
a
t
e
_
t
a
s
k
(

s
e
l
f
.
_
r
e
s
u
m
e
_
p
a
r
k
e
d
(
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
_
i
d
,

a
g
e
n
t
_
n
a
m
e
)

)

r
e
t
u
r
n

T
r
u
e

a
s
y
n
c

d
e
f

_
r
e
s
u
m
e
_
p
a
r
k
e
d
(

s
e
l
f
,

a
g
e
n
t
:

A
n
y
,

m
o
d
e
l
_
i
d
:

s
t
r
,

a
g
e
n
t
_
n
a
m
e
:

s
t
r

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
D
r
i
v
e

t
h
e

p
a
r
k
e
d

p
e
e
r
s
,

t
h
e
n

t
h
e

p
a
r
e
n
t
'
s

p
a
s
s
.

T
h
e

p
e
e
r
s

r
e
s
u
m
e

f
i
r
s
t
:

e
a
c
h

d
e
l
i
v
e
r
s

i
t
s

f
i
n
a
l

o
u
t
p
u
t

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

c
a
l
l
'
s

t
o
o
l

r
e
t
u
r
n
.

A

p
e
e
r

s
t
i
l
l

p
a
r
k
e
d

w
h
e
n

t
h
e

p
a
s
s

w
o
u
l
d

s
t
a
r
t

k
e
e
p
s

t
h
e

w
h
o
l
e

r
u
n

p
a
r
k
e
d
;

t
h
e

u
s
e
r

a
n
s
w
e
r
s

t
h
e

n
e
w

c
a
l
l
s

a
n
d

t
h
e

s
a
m
e

m
e
t
h
o
d

c
o
n
t
i
n
u
e
s
.

:
p
a
r
a
m

a
g
e
n
t
:

T
h
e

r
e
b
u
i
l
t

p
a
r
e
n
t

a
g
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
o
d
e
l
_
i
d
:

R
e
c
o
r
d
e
d

w
i
t
h

t
h
e

o
u
t
c
o
m
e
.

:
p
a
r
a
m

a
g
e
n
t
_
n
a
m
e
:

T
h
e

l
o
g
i
c
a
l

n
a
m
e

r
e
c
o
r
d
e
d

o
n

t
h
e

p
a
s
s
'
s

s
t
e
p
s
.

"
"
"

d
e
l
i
v
e
r
e
d

=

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
d
r
i
v
e
_
p
a
r
k
e
d
_
p
e
e
r
s
(
d
i
c
t
(
s
e
l
f
.
_
p
r
e
d
e
l
i
v
e
r
e
d
)
)

i
f

d
e
l
i
v
e
r
e
d

i
s

N
o
n
e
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
.
m
e
s
s
a
g
e
s

i
m
p
o
r
t

D
e
f
e
r
r
e
d
T
o
o
l
R
e
s
u
l
t
s

a
p
p
r
o
v
a
l
s
,

c
a
l
l
s

=

_
p
a
r
e
n
t
_
r
e
s
u
m
e
_
r
e
s
u
l
t
s
(

s
e
l
f
.
_
r
e
s
u
m
e
_
p
a
y
l
o
a
d
(
)
,

s
e
t
(
s
e
l
f
.
_
p
a
r
k
e
d
_
r
e
s
t
)
,

d
e
l
i
v
e
r
e
d

)

s
e
l
f
.
p
e
n
d
i
n
g

=

{
}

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
r
e
s
u
m
e
(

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
_
i
d
,

D
e
f
e
r
r
e
d
T
o
o
l
R
e
s
u
l
t
s
(
a
p
p
r
o
v
a
l
s
=
a
p
p
r
o
v
a
l
s
,

c
a
l
l
s
=
c
a
l
l
s
)
,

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
r
e
s
u
m
e
(
s
e
l
f
,

a
g
e
n
t
:

A
n
y
,

m
o
d
e
l
_
i
d
:

s
t
r
,

d
e
f
e
r
r
e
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
D
r
i
v
e

t
h
e

r
e
s
u
m
e
d

p
a
s
s

t
o

i
t
s

e
n
d
,

a
s

a

l
i
v
e

r
u
n

w
o
u
l
d
.

:
p
a
r
a
m

a
g
e
n
t
:

T
h
e

b
u
i
l
t

a
g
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
o
d
e
l
_
i
d
:

R
e
c
o
r
d
e
d

w
i
t
h

t
h
e

o
u
t
c
o
m
e
.

:
p
a
r
a
m

d
e
f
e
r
r
e
d
:

T
h
e

d
e
c
i
s
i
o
n
s

t
o

r
e
s
u
m
e

w
i
t
h
.

"
"
"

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
.
m
e
s
s
a
g
e
s

i
m
p
o
r
t

D
e
f
e
r
r
e
d
T
o
o
l
R
e
q
u
e
s
t
s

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
l
y
_
w
o
r
k
i
n
g
_
h
i
s
t
o
r
y
(
)

s
e
l
f
.
s
t
a
t
e

=

"
r
u
n
n
i
n
g
"

k
w
a
r
g
s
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

"
o
u
t
p
u
t
_
t
y
p
e
"
:

[
s
t
r
,

D
e
f
e
r
r
e
d
T
o
o
l
R
e
q
u
e
s
t
s
]
,

#

A

r
e
s
u
m
e
d

p
a
s
s

i
s

t
h
e

s
a
m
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

w
i
t
h

t
h
e

s
a
m
e

#

c
u
m
u
l
a
t
i
v
e

u
s
a
g
e
,

s
o

i
t

n
e
e
d
s

t
h
e

s
a
m
e

u
n
b
o
u
n
d
e
d

b
u
d
g
e
t
.

"
u
s
a
g
e
_
l
i
m
i
t
s
"
:

_
u
n
b
o
u
n
d
e
d
_
u
s
a
g
e
(
)
,

#

T
h
e

d
e
c
i
s
i
o
n
s

t
h
i
s

r
e
s
u
m
e

e
x
i
s
t
s

t
o

d
e
l
i
v
e
r
;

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
m

#

t
h
e

p
a
s
s

s
i
m
p
l
y

p
a
r
k
s

a
g
a
i
n

o
n

t
h
e

s
a
m
e

c
a
l
l
s
.

"
d
e
f
e
r
r
e
d
_
t
o
o
l
_
r
e
s
u
l
t
s
"
:

d
e
f
e
r
r
e
d
,

#

T
h
e

p
e
r
-
p
a
s
s

o
b
s
e
r
v
e
r
,

n
o
t

t
h
e

c
a
c
h
e
d

a
g
e
n
t
'
s
.

"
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
"
:

s
e
l
f
.
_
r
u
n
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
(
)
,

}

i
f

s
e
l
f
.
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

#

A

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

c
a
r
r
i
e
s

i
t
s

o
w
n

i
d
;

n
a
m
i
n
g

o
n
e

a
s

w
e
l
l

i
s

#

a
m
b
i
g
u
o
u
s
.

k
w
a
r
g
s
[
"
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
"
]

=

s
e
l
f
.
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

e
l
s
e
:

k
w
a
r
g
s
[
"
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
_
i
d
"
]

=

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d

i
f

s
e
l
f
.
d
e
p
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

k
w
a
r
g
s
[
"
d
e
p
s
"
]

=

s
e
l
f
.
d
e
p
s

t
r
y
:

a
s
y
n
c

w
i
t
h

a
g
e
n
t
.
r
u
n
_
s
t
r
e
a
m
_
e
v
e
n
t
s
(
*
*
k
w
a
r
g
s
)

a
s

e
v
e
n
t
s
:

s
e
l
f
.
_
a
c
t
i
v
e
_
r
u
n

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
v
e
n
t
s
,

"
r
u
n
"
,

N
o
n
e
)

a
s
y
n
c

f
o
r

e
v
e
n
t

i
n

e
v
e
n
t
s
:

r
e
s
u
l
t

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
v
e
n
t
,

"
r
e
s
u
l
t
"
,

N
o
n
e
)

i
f

r
e
s
u
l
t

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

b
r
e
a
k

s
e
l
f
.
p
u
s
h
(
e
v
e
n
t
)

e
x
c
e
p
t

a
s
y
n
c
i
o
.
C
a
n
c
e
l
l
e
d
E
r
r
o
r
:

r
a
i
s
e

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

r
e
c
o
r
d
e
d

s
e
l
f
.
s
t
a
t
e

=

"
f
a
i
l
e
d
"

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
p
e
r
s
i
s
t
_
f
a
i
l
u
r
e
(

_
f
a
i
l
u
r
e
_
d
e
t
a
i
l
(
e
x
c
,

m
o
d
e
l
_
i
d
,

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
)
,

l
i
s
t
(
s
e
l
f
.
_
f
u
l
l
_
h
i
s
t
o
r
y

o
r

s
e
l
f
.
h
i
s
t
o
r
y

o
r

[
]
)
,

e
x
c
,

)

s
e
l
f
.
d
e
t
a
i
l

=

_
f
a
i
l
u
r
e
_
d
e
t
a
i
l
(
e
x
c
,

m
o
d
e
l
_
i
d
,

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
)

#

L
o
g
g
e
d

f
o
r

t
h
e

s
a
m
e

r
e
a
s
o
n

t
h
e

l
i
v
e

p
a
t
h

l
o
g
s

i
t
:

a

r
e
s
u
m
e
d

#

p
a
s
s

t
h
a
t

f
a
i
l
s

i
s

a

f
a
i
l
e
d

t
u
r
n
,

a
n
d

t
h
e

t
e
r
m
i
n
a
l

i
s

w
h
e
r
e

#

t
h
e

o
p
e
r
a
t
o
r

l
o
o
k
s
.

l
o
g
g
e
r
.
e
x
c
e
p
t
i
o
n
(
"
r
e
s
u
m
e
d

t
u
r
n

F
A
I
L
E
D
:

{
}
"
,

s
e
l
f
.
d
e
t
a
i
l
)

s
e
l
f
.
o
u
t
c
o
m
e

=

{

"
k
i
n
d
"
:

"
r
u
n
"
,

"
d
e
t
a
i
l
"
:

s
e
l
f
.
d
e
t
a
i
l
,

"
s
u
c
c
e
s
s
"
:

F
a
l
s
e
,

}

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
s
e
t
t
l
e
(
)

s
e
l
f
.
_
d
o
n
e
.
s
e
t
(
)

r
e
t
u
r
n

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
f
i
n
i
s
h
_
p
a
s
s
(
r
e
s
u
l
t
)

s
e
l
f
.
s
t
a
t
e

=

"
d
o
n
e
"

s
e
l
f
.
o
u
t
c
o
m
e

=

N
o
n
e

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
s
e
t
t
l
e
(
)

s
e
l
f
.
_
d
o
n
e
.
s
e
t
(
)

d
e
f

_
r
u
n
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
(
s
e
l
f
)

-
>

l
i
s
t
[
A
n
y
]
:

"
"
"
T
h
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
i
e
s

O
N
E

p
a
s
s

r
u
n
s

w
i
t
h
.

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

a

p
e
r
-
r
u
n

o
b
s
e
r
v
e
r
:

i
t

h
o
l
d
s

t
h
e

r
u
n
'
s

f
r
o
n
t
i
e
r

a
n
d

s
n
a
p
s
h
o
t
s

e
a
c
h

s
e
t
t
l
e
d

s
t
e
p
.

T
h
e

a
g
e
n
t

i
s

n
o
w

b
u
i
l
t

o
n
c
e

p
e
r

s
e
s
s
i
o
n

a
n
d

c
a
c
h
e
d
,

s
o

c
a
r
r
y
i
n
g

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

o
n

i
t

w
o
u
l
d

h
a
n
d

t
h
e

s
e
c
o
n
d

p
a
s
s

t
h
e

f
i
r
s
t

p
a
s
s
'
s

o
b
s
e
r
v
e
r

—

r
u
n

2
'
s

s
t
e
p
s

r
e
c
o
r
d
e
d

a
g
a
i
n
s
t

r
u
n

1
'
s

f
r
o
n
t
i
e
r
.

B
u
i
l
d
i
n
g

o
n
e

h
e
r
e

m
a
k
e
s

i
t
s

l
i
f
e
t
i
m
e

t
h
e

p
a
s
s
.

T
h
e

s
t
o
r
e

i
s

s
h
a
r
e
d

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

(
`
s
t
e
p
_
s
t
o
r
e
(
)
`

c
a
c
h
e
s

i
t
)
,

s
o

t
h
i
s

i
s

o
n
e

s
m
a
l
l

o
b
j
e
c
t

p
e
r

p
a
s
s
,

n
o
t

o
n
e

d
a
t
a
b
a
s
e

h
a
n
d
l
e
.

A
n

u
n
a
v
a
i
l
a
b
l
e

o
b
s
e
r
v
e
r

r
e
t
u
r
n
s

e
m
p
t
y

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
a
i
s
i
n
g
:

t
h
e

p
o
o
l

i
s

s
t
a
r
t
e
d

b
y

t
h
e

s
e
r
v
e
r
'
s

l
i
f
e
s
p
a
n

a
n
d

a
b
s
e
n
t

i
n

a

b
a
r
e

p
r
o
c
e
s
s
,

a
n
d

a

t
u
r
n

m
u
s
t

n
o
t

b
e

l
o
s
t

t
o

i
t
s

o
w
n

r
e
c
o
r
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

r
e
c
o
r
d
i
n
g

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
,

o
r

e
m
p
t
y

w
h
e
n

i
t

c
a
n
n
o
t

b
u
i
l
d
.

"
"
"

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

s
t
e
p
_
s
t
o
r
e

r
e
c
o
r
d
i
n
g

=

s
t
e
p
_
s
t
o
r
e
.
p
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
y
(

s
e
l
f
.
a
g
e
n
t
_
n
a
m
e

o
r

"
g
e
n
e
r
a
l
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

t
u
r
n

o
u
t
l
i
v
e
s

i
t
s

r
e
c
o
r
d
e
r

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
s
t
e
p

r
e
c
o
r
d
i
n
g

u
n
a
v
a
i
l
a
b
l
e

t
h
i
s

p
a
s
s
:

{
}
"
,

e
x
c
)

r
e
t
u
r
n

[
]

r
e
t
u
r
n

[
r
e
c
o
r
d
i
n
g
]

i
f

r
e
c
o
r
d
i
n
g

i
s

n
o
t

N
o
n
e

e
l
s
e

[
]

a
s
y
n
c

d
e
f

_
r
u
n
(

s
e
l
f
,

a
g
e
n
t
:

A
n
y
,

p
r
o
m
p
t
:

s
t
r
,

m
o
d
e
l
_
i
d
:

s
t
r
,

h
i
s
t
o
r
y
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
D
r
i
v
e

t
h
e

t
u
r
n
:

r
u
n

u
n
t
i
l

i
t

c
o
m
p
l
e
t
e
s

o
r

p
a
r
k
s

o
n

a

g
a
t
e
.

A

p
a
s
s

t
h
a
t

e
n
d
s

o
n

`
`
D
e
f
e
r
r
e
d
T
o
o
l
R
e
q
u
e
s
t
s
`
`

p
a
r
k
s

t
h
e

r
u
n

—

t
h
e

p
e
n
d
i
n
g

c
a
l
l
s

a
r
e

k
e
p
t
,

a
n
d

t
h
e

n
e
x
t

r
e
q
u
e
s
t
'
s

d
e
c
i
s
i
o
n
s

r
e
s
u
m
e

i
t

i
n
t
o

a
n
o
t
h
e
r

p
a
s
s
,

e
x
a
c
t
l
y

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
n
s
w
e
r
s

o
n
e

c
a
r
d

a
t

a

t
i
m
e
.

"
"
"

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
.
m
e
s
s
a
g
e
s

i
m
p
o
r
t

D
e
f
e
r
r
e
d
T
o
o
l
R
e
q
u
e
s
t
s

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
l
y
_
w
o
r
k
i
n
g
_
h
i
s
t
o
r
y
(
h
i
s
t
o
r
y
)

k
w
a
r
g
s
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

"
o
u
t
p
u
t
_
t
y
p
e
"
:

[
s
t
r
,

D
e
f
e
r
r
e
d
T
o
o
l
R
e
q
u
e
s
t
s
]
,

#

T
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

u
s
a
g
e

i
s

c
u
m
u
l
a
t
i
v
e
,

s
o

t
h
e

l
i
b
r
a
r
y

d
e
f
a
u
l
t

#

w
o
u
l
d

b
e
c
o
m
e

a

p
e
r
-
s
e
s
s
i
o
n

d
e
a
t
h

(
s
e
e

_
u
n
b
o
u
n
d
e
d
_
u
s
a
g
e
)
.

"
u
s
a
g
e
_
l
i
m
i
t
s
"
:

_
u
n
b
o
u
n
d
e
d
_
u
s
a
g
e
(
)
,

#

T
h
e

p
e
r
-
p
a
s
s

o
b
s
e
r
v
e
r
,

n
o
t

t
h
e

c
a
c
h
e
d

a
g
e
n
t
'
s
.

"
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
"
:

s
e
l
f
.
_
r
u
n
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
(
)
,

}

i
f

s
e
l
f
.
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

#

C
o
n
t
i
n
u
e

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

o
w
n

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

-

i
t
s

u
s
a
g
e

a
n
d

a
n
y

#

c
a
l
l
s

i
t

i
s

p
a
r
k
e
d

o
n

t
r
a
v
e
l

w
i
t
h

i
t
,

w
h
i
c
h

a

r
e
b
u
i
l
t

#

m
e
s
s
a
g
e

l
i
s
t

c
a
n
n
o
t

c
a
r
r
y
.

T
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

c
a
r
r
i
e
s

i
t
s

o
w
n

#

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
_
i
d
,

s
o

p
a
s
s
i
n
g

o
n
e

h
e
r
e

t
o
o

i
s

a
m
b
i
g
u
o
u
s
.

k
w
a
r
g
s
[
"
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
"
]

=

s
e
l
f
.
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

e
l
s
e
:

k
w
a
r
g
s
[
"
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
_
i
d
"
]

=

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d

i
f

h
i
s
t
o
r
y
:

k
w
a
r
g
s
[
"
m
e
s
s
a
g
e
_
h
i
s
t
o
r
y
"
]

=

l
i
s
t
(
h
i
s
t
o
r
y
)

i
f

s
e
l
f
.
d
e
p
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

k
w
a
r
g
s
[
"
d
e
p
s
"
]

=

s
e
l
f
.
d
e
p
s

c
u
r
r
e
n
t

=

p
r
o
m
p
t

#

H
o
w

m
a
n
y

t
i
m
e
s

t
h
i
s

t
u
r
n

h
a
s

b
e
e
n

c
a
u
g
h
t

n
a
r
r
a
t
i
n
g

t
o
o
l

r
e
s
u
l
t
s

#

i
t

n
e
v
e
r

c
a
l
l
e
d

f
o
r
.

B
o
u
n
d
e
d
,

s
o

a

m
o
d
e
l

t
h
a
t

w
i
l
l

n
o
t

s
t
o
p

i
s

#

f
a
i
l
e
d

w
i
t
h

a

n
a
m
e
d

r
e
a
s
o
n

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

l
o
o
p
i
n
g
.

f
a
b
r
i
c
a
t
i
o
n
s

=

0

w
h
i
l
e

n
o
t

s
e
l
f
.
c
a
n
c
e
l
l
e
d
:

#

R
e
a
d

t
h
e

c
h
o
i
c
e

a
g
a
i
n

b
e
f
o
r
e

e
a
c
h

p
a
s
s
:

t
h
e

u
s
e
r

m
a
y

h
a
v
e

#

p
i
c
k
e
d

a
n
o
t
h
e
r

m
o
d
e
l

w
h
i
l
e

t
h
i
s

r
u
n

w
a
s

p
a
r
k
e
d

o
r

w
o
r
k
i
n
g
.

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
r
e
f
r
e
s
h
_
r
e
c
o
r
d
e
d
_
m
o
d
e
l
(
)

t
r
y
:

#

T
h
e

n
a
t
i
v
e

e
v
e
n
t

s
t
r
e
a
m
:

e
v
e
r
y

e
v
e
n
t

t
h
i
s

p
a
s
s

p
r
o
d
u
c
e
s

#

i
s

p
u
s
h
e
d

a
s

i
t

a
r
r
i
v
e
s
,

s
o

t
h
e

b
r
o
w
s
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

t
u
r
n

#

w
h
i
l
e

i
t

h
a
p
p
e
n
s

i
n
s
t
e
a
d

o
f

w
a
i
t
i
n
g

f
o
r

i
t

t
o

f
i
n
i
s
h
.

#

T
h
e

i
t
e
r
a
t
o
r

e
n
d
s

w
i
t
h

o
n
e

r
e
s
u
l
t

e
v
e
n
t
,

w
h
i
c
h

i
s

t
h
e

#

p
a
s
s
'
s

o
u
t
c
o
m
e

—

t
h
e

s
a
m
e

e
v
e
n
t
s

a
n
d

r
e
s
u
l
t

a

r
e
c
o
r
d
e
d

#

r
u
n

w
o
u
l
d

h
a
v
e

p
r
o
d
u
c
e
d
.

a
s
y
n
c

w
i
t
h

a
g
e
n
t
.
r
u
n
_
s
t
r
e
a
m
_
e
v
e
n
t
s
(
c
u
r
r
e
n
t
,

*
*
k
w
a
r
g
s
)

a
s

e
v
e
n
t
s
:

s
e
l
f
.
_
a
c
t
i
v
e
_
r
u
n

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
v
e
n
t
s
,

"
r
u
n
"
,

N
o
n
e
)

a
s
y
n
c

f
o
r

e
v
e
n
t

i
n

e
v
e
n
t
s
:

r
e
s
u
l
t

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
v
e
n
t
,

"
r
e
s
u
l
t
"
,

N
o
n
e
)

i
f

r
e
s
u
l
t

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

b
r
e
a
k

s
e
l
f
.
p
u
s
h
(
e
v
e
n
t
)

e
x
c
e
p
t

a
s
y
n
c
i
o
.
C
a
n
c
e
l
l
e
d
E
r
r
o
r
:

r
a
i
s
e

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

r
e
c
o
r
d
e
d

s
e
l
f
.
s
t
a
t
e

=

"
f
a
i
l
e
d
"

#

T
h
e

t
u
r
n

t
h
a
t

j
u
s
t

d
i
e
d

i
s

w
r
i
t
t
e
n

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

e
l
s
e
:

#

t
h
i
s

i
s

t
h
e

o
n
l
y

m
o
m
e
n
t

i
t
s

m
e
s
s
a
g
e
s

e
x
i
s
t

a
n
y
w
h
e
r
e

b
u
t

#

t
h
e

b
r
o
w
s
e
r
,

a
n
d

l
o
s
i
n
g

t
h
e
m

i
s

t
h
e

d
i
s
a
p
p
e
a
r
a
n
c
e
.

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
p
e
r
s
i
s
t
_
f
a
i
l
u
r
e
(

_
f
a
i
l
u
r
e
_
d
e
t
a
i
l
(
e
x
c
,

m
o
d
e
l
_
i
d
,

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
)
,

l
i
s
t
(
s
e
l
f
.
_
f
u
l
l
_
h
i
s
t
o
r
y

o
r

h
i
s
t
o
r
y

o
r

[
]
)
,

e
x
c
,

p
r
o
m
p
t
,

)

#

N
a
m
e
d
,

n
o
t

b
a
r
e
:

s
e
e

_
f
a
i
l
u
r
e
_
d
e
t
a
i
l
.

T
h
e

e
x
c
e
p
t
i
o
n
'
s

#

o
w
n

t
e
x
t

i
s

k
e
p
t

v
e
r
b
a
t
i
m

a
n
d

w
h
a
t

w
a
s

b
e
i
n
g

a
t
t
e
m
p
t
e
d

#

r
i
d
e
s

w
i
t
h

i
t
,

s
o

"
C
o
n
n
e
c
t
i
o
n

e
r
r
o
r
.
"

i
s

r
e
a
d
a
b
l
e

a
s

a

#

s
p
e
c
i
f
i
c

c
a
u
s
e

i
n
s
t
e
a
d

o
f

a

g
e
n
e
r
i
c

o
n
e
.

s
e
l
f
.
d
e
t
a
i
l

=

_
f
a
i
l
u
r
e
_
d
e
t
a
i
l
(
e
x
c
,

m
o
d
e
l
_
i
d
,

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
)

#

L
O
G
G
E
D
,

n
o
t

j
u
s
t

c
a
r
r
i
e
d
.

T
h
i
s

i
s

t
h
e

l
i
n
e

t
h
a
t

m
a
k
e
s

a

#

f
a
i
l
e
d

t
u
r
n

v
i
s
i
b
l
e

i
n

t
h
e

t
e
r
m
i
n
a
l

a
t

t
h
e

m
o
m
e
n
t

i
t

#

f
a
i
l
s
.

W
i
t
h
o
u
t

i
t

t
h
e

f
a
i
l
u
r
e

l
i
v
e
s

o
n
l
y

o
n

t
h
i
s

#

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

o
b
j
e
c
t
,

w
h
i
c
h

`
f
o
r
g
e
t
`

d
r
o
p
s

a
t

t
h
e

e
n
d

o
f

#

t
h
e

t
u
r
n
,

s
o

t
h
e

o
p
e
r
a
t
o
r
'
s

l
o
g

h
o
l
d
s

n
o
t
h
i
n
g

b
u
t

2
0
0

#

O
K
s

w
h
i
l
e

t
h
e

u
s
e
r
'
s

m
e
s
s
a
g
e
s

d
i
s
a
p
p
e
a
r
.

O
b
s
e
r
v
e
d
:

a

#

p
r
o
v
i
d
e
r

5
0
0

o
n

a

l
i
v
e

t
u
r
n
,

r
e
c
o
r
d
e
d

i
n

#

s
t
e
p
_
p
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
_
e
v
e
n
t
s
.
e
r
r
o
r

a
n
d

n
o
w
h
e
r
e

e
l
s
e
.

l
o
g
g
e
r
.
e
x
c
e
p
t
i
o
n
(
"
t
u
r
n

F
A
I
L
E
D
:

{
}
"
,

s
e
l
f
.
d
e
t
a
i
l
)

s
e
l
f
.
o
u
t
c
o
m
e

=

{

"
k
i
n
d
"
:

"
r
u
n
"
,

"
d
e
t
a
i
l
"
:

s
e
l
f
.
d
e
t
a
i
l
,

"
s
u
c
c
e
s
s
"
:

F
a
l
s
e
,

}

b
r
e
a
k

o
u
t
p
u
t

=

g
e
t
a
t
t
r
(
r
e
s
u
l
t
,

"
o
u
t
p
u
t
"
,

N
o
n
e
)

i
f

i
s
i
n
s
t
a
n
c
e
(
o
u
t
p
u
t
,

D
e
f
e
r
r
e
d
T
o
o
l
R
e
q
u
e
s
t
s
)
:

#

P
a
r
k

u
n
t
i
l

t
h
e

u
s
e
r

d
e
c
i
d
e
s

(
s
e
e

`
`
_
a
w
a
i
t
_
p
a
r
k
`
`
)
.

i
f

n
o
t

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
w
a
i
t
_
p
a
r
k
(

a
g
e
n
t
,

r
e
s
u
l
t
,

p
e
n
d
i
n
g
_
c
a
l
l
s
(
o
u
t
p
u
t
)
,

k
w
a
r
g
s

)
:

b
r
e
a
k

#

T
h
e

r
e
s
u
m
e

c
o
n
t
i
n
u
e
s

t
h
e

S
A
M
E

t
u
r
n
:

t
h
e

p
a
s
s
'
s

h
i
s
t
o
r
y

#

t
r
a
v
e
l
s

w
i
t
h

i
t
,

o
r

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

i
s

h
a
n
d
e
d

t
o
o
l

r
e
s
u
l
t
s

#

f
o
r

a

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

i
t

c
a
n
n
o
t

s
e
e
.

i
f

s
e
l
f
.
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

#

T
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

c
a
r
r
i
e
s

i
t
s

o
w
n

i
d
;

t
h
e

p
a
s
s
-
s
t
a
r
t

#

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
_
i
d

w
o
u
l
d

m
a
k
e

t
h
e

p
a
i
r

a
m
b
i
g
u
o
u
s
.

k
w
a
r
g
s
.
p
o
p
(
"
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
_
i
d
"
,

N
o
n
e
)

k
w
a
r
g
s
[
"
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
"
]

=

s
e
l
f
.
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

e
l
s
e
:

k
w
a
r
g
s
[
"
m
e
s
s
a
g
e
_
h
i
s
t
o
r
y
"
]

=

l
i
s
t
(
s
e
l
f
.
h
i
s
t
o
r
y
)

s
e
l
f
.
s
t
a
t
e

=

"
r
u
n
n
i
n
g
"

c
u
r
r
e
n
t

=

_
s
t
e
e
r
_
t
e
x
t
(
s
e
l
f
)

c
o
n
t
i
n
u
e

#

A

p
a
s
s

t
h
a
t

r
e
p
o
r
t
s

t
o
o
l

r
e
s
u
l
t
s

f
o
r

c
a
l
l
s

i
t

n
e
v
e
r

m
a
d
e

i
s

#

n
o
t

a

t
u
r
n

b
e
r
g

a
c
c
e
p
t
s
.

I
t

i
s

c
a
u
g
h
t

h
e
r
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

#

t
r
u
s
t
e
d
,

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

c
o
s
t

o
f

t
r
u
s
t
i
n
g

i
t

i
s

a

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

#

a
b
o
u
t

f
i
l
e
s

t
h
a
t

d
o

n
o
t

e
x
i
s
t

a
n
d

a

w
r
i
t
e

t
h
e

u
s
e
r

i
s

t
o
l
d

#

h
a
p
p
e
n
e
d
.

T
h
e

m
o
d
e
l

i
s

t
o
l
d

w
h
a
t

i
t

d
i
d

a
n
d

a
s
k
e
d

t
o

u
s
e

#

i
t
s

t
o
o
l
s
;

i
f

i
t

w
i
l
l

n
o
t
,

t
h
e

t
u
r
n

f
a
i
l
s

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
a
b
r
i
c
a
t
i
n
g

a
g
a
i
n
.

#

A

p
a
s
s

t
h
a
t

r
e
p
o
r
t
s

t
o
o
l

r
e
s
u
l
t
s

f
o
r

c
a
l
l
s

i
t

n
e
v
e
r

m
a
d
e

i
s

#

n
o
t

a

t
u
r
n

b
e
r
g

a
c
c
e
p
t
s
,

s
o

i
t

i
s

c
h
e
c
k
e
d

h
e
r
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

#

t
r
u
s
t
e
d
:

s
e
e

_
g
u
a
r
d
_
a
g
a
i
n
s
t
_
f
a
b
r
i
c
a
t
i
o
n
.

g
a
t
e

=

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
g
u
a
r
d
_
a
g
a
i
n
s
t
_
f
a
b
r
i
c
a
t
i
o
n
(

r
e
s
u
l
t
,

a
t
t
e
m
p
t
=
f
a
b
r
i
c
a
t
i
o
n
s
,

k
w
a
r
g
s
=
k
w
a
r
g
s
,

m
o
d
e
l
_
i
d
=
m
o
d
e
l
_
i
d
,

h
i
s
t
o
r
y
=
h
i
s
t
o
r
y
,

p
r
o
m
p
t
=
p
r
o
m
p
t
,

)

i
f

g
a
t
e

i
s

_
G
A
T
E
_
F
A
I
L
E
D
:

f
a
b
r
i
c
a
t
i
o
n
s

+
=

1

b
r
e
a
k

i
f

g
a
t
e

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

f
a
b
r
i
c
a
t
i
o
n
s

+
=

1

c
u
r
r
e
n
t

=

g
a
t
e

c
o
n
t
i
n
u
e

#

A

m
e
s
s
a
g
e

s
e
n
t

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
a
s
s

r
a
n

i
s

s
t
e
e
r
i
n
g
,

a
n
d

i
t

i
s

#

n
o
t

a
n

i
n
t
e
r
r
u
p
t
i
o
n
:

i
t

w
a
i
t
s

f
o
r

t
h
e

b
o
u
n
d
a
r
y

a
n
d

t
h
e

w
o
r
k

#

c
o
n
t
i
n
u
e
s
.

I
t

u
s
e
d

t
o

b
e

d
r
a
i
n
e
d

o
n
l
y

a
t

a

p
a
r
k
,

s
o

a

#

m
e
s
s
a
g
e

s
e
n
t

m
i
d
-
p
a
s
s

w
a
s

d
r
o
p
p
e
d

o
u
t
r
i
g
h
t

w
h
e
n

t
h
e

t
u
r
n

#

e
n
d
e
d

n
o
r
m
a
l
l
y

-

t
h
e

u
s
e
r
'
s

w
o
r
d
s

s
i
m
p
l
y

n
o
t

h
a
p
p
e
n
i
n
g
,

#

w
h
i
c
h

r
e
a
d
s

a
s

t
h
e

r
u
n

h
a
v
i
n
g

i
g
n
o
r
e
d

t
h
e
m
.

s
t
e
e
r
e
d

=

_
s
t
e
e
r
_
t
e
x
t
(
s
e
l
f
)

i
f

s
t
e
e
r
e
d
:

s
e
l
f
.
_
c
a
r
r
y
_
i
n
t
o
_
n
e
x
t
_
p
a
s
s
(
k
w
a
r
g
s
)

c
u
r
r
e
n
t

=

s
t
e
e
r
e
d

c
o
n
t
i
n
u
e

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
f
i
n
i
s
h
_
p
a
s
s
(
r
e
s
u
l
t
)

s
e
l
f
.
s
t
a
t
e

=

"
d
o
n
e
"

s
e
l
f
.
o
u
t
c
o
m
e

=

N
o
n
e

b
r
e
a
k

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
s
e
t
t
l
e
(
)

s
e
l
f
.
_
d
o
n
e
.
s
e
t
(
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
g
u
a
r
d
_
a
g
a
i
n
s
t
_
f
a
b
r
i
c
a
t
i
o
n
(

s
e
l
f
,

r
e
s
u
l
t
:

A
n
y
,

*
,

a
t
t
e
m
p
t
:

i
n
t
,

k
w
a
r
g
s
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
,

m
o
d
e
l
_
i
d
:

s
t
r
,

h
i
s
t
o
r
y
:

A
n
y
,

p
r
o
m
p
t
:

s
t
r
,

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
R
e
j
e
c
t

a

p
a
s
s

t
h
a
t

n
a
r
r
a
t
e
s

t
o
o
l

r
e
s
u
l
t
s

i
t

n
e
v
e
r

c
a
l
l
e
d

f
o
r
.

T
h
e

c
o
s
t

o
f

a
c
c
e
p
t
i
n
g

o
n
e

i
s

a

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

a
b
o
u
t

f
i
l
e
s

t
h
a
t

d
o

n
o
t

e
x
i
s
t

a
n
d

a

w
r
i
t
e

t
h
e

u
s
e
r

i
s

t
o
l
d

h
a
p
p
e
n
e
d

-

t
h
e

f
a
i
l
u
r
e

m
o
d
e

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
d

t
u
r
n

s
h
o
w
e
d
.

S
o

t
h
e

p
a
s
s

i
s

l
o
g
g
e
d
,

t
h
e

m
o
d
e
l

i
s

t
o
l
d

w
h
a
t

i
t

d
i
d

a
n
d

a
s
k
e
d

t
o

u
s
e

i
t
s

t
o
o
l
s
,

a
n
d

i
f

i
t

w
i
l
l

n
o
t
,

t
h
e

t
u
r
n

f
a
i
l
s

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

f
a
b
r
i
c
a
t
i
n
g

a
g
a
i
n
.

T
h
e

f
a
b
r
i
c
a
t
e
d

p
a
s
s

i
s

k
e
p
t

i
n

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
o

t
h
e

m
o
d
e
l

s
e
e
s

i
t
s

o
w
n

w
o
r
d
s
;

t
h
e

c
o
r
r
e
c
t
i
o
n

i
s

t
h
e

p
r
o
m
p
t

f
o
r

t
h
e

n
e
x
t

p
a
s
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
u
l
t
:

T
h
e

p
a
s
s

t
h
a
t

j
u
s
t

r
a
n
.

:
p
a
r
a
m

a
t
t
e
m
p
t
:

H
o
w

m
a
n
y

t
i
m
e
s

t
h
i
s

t
u
r
n

h
a
s

a
l
r
e
a
d
y

b
e
e
n

c
a
u
g
h
t
.

:
p
a
r
a
m

k
w
a
r
g
s
:

T
h
e

r
u
n
'
s

k
e
y
w
o
r
d

a
r
g
u
m
e
n
t
s
,

r
e
-
p
o
i
n
t
e
d

i
n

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

m
o
d
e
l
_
i
d
:

R
e
c
o
r
d
e
d

w
i
t
h

t
h
e

f
a
i
l
u
r
e
.

:
p
a
r
a
m

h
i
s
t
o
r
y
:

T
h
e

t
u
r
n
'
s

p
r
i
o
r

m
e
s
s
a
g
e
s
,

f
o
r

t
h
e

f
a
i
l
u
r
e

w
r
i
t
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
m
p
t
:

T
h
e

t
u
r
n
'
s

u
s
e
r

m
e
s
s
a
g
e
,

f
o
r

t
h
e

f
a
i
l
u
r
e

w
r
i
t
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

c
o
r
r
e
c
t
e
d

p
r
o
m
p
t

t
o

r
e
t
r
y

w
i
t
h
,

`
`
_
G
A
T
E
_
F
A
I
L
E
D
`
`

w
h
e
n

t
h
e

t
u
r
n

m
u
s
t

f
a
i
l
,

o
r

`
`
N
o
n
e
`
`

w
h
e
n

t
h
e
r
e

i
s

n
o
t
h
i
n
g

t
o

c
o
r
r
e
c
t
.

"
"
"

i
n
v
e
n
t
e
d

=

_
f
a
b
r
i
c
a
t
e
d
_
t
o
o
l
_
r
e
s
u
l
t
s
(
r
e
s
u
l
t
)

i
f

n
o
t

i
n
v
e
n
t
e
d
:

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

c
a
u
g
h
t

=

a
t
t
e
m
p
t

+

1

l
o
g
g
e
r
.
e
r
r
o
r
(

"
t
u
r
n

{
}

n
a
r
r
a
t
e
d

{
}

t
o
o
l

r
e
s
u
l
t
(
s
)

i
t

n
e
v
e
r

c
a
l
l
e
d

f
o
r

"

"
(
a
t
t
e
m
p
t

{
}
)
"
,

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
,

l
e
n
(
i
n
v
e
n
t
e
d
)
,

c
a
u
g
h
t
,

)

i
f

c
a
u
g
h
t

<
=

_
F
A
B
R
I
C
A
T
I
O
N
_
R
E
T
R
I
E
S
:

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

=

g
e
t
a
t
t
r
(
r
e
s
u
l
t
,

"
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
"
,

N
o
n
e
)

i
f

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

s
e
l
f
.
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

=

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

k
w
a
r
g
s
[
"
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
"
]

=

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

e
l
s
e
:

s
e
l
f
.
h
i
s
t
o
r
y

=

l
i
s
t
(
r
e
s
u
l
t
.
a
l
l
_
m
e
s
s
a
g
e
s
(
)
)

k
w
a
r
g
s
[
"
m
e
s
s
a
g
e
_
h
i
s
t
o
r
y
"
]

=

l
i
s
t
(
s
e
l
f
.
h
i
s
t
o
r
y
)

s
e
l
f
.
s
t
a
t
e

=

"
r
u
n
n
i
n
g
"

r
e
t
u
r
n

_
f
a
b
r
i
c
a
t
i
o
n
_
f
e
e
d
b
a
c
k
(
i
n
v
e
n
t
e
d
)

d
e
t
a
i
l

=

(

"
t
h
e

m
o
d
e
l

d
e
s
c
r
i
b
e
d

t
o
o
l

r
e
s
u
l
t
s

f
o
r

t
o
o
l

c
a
l
l
s

i
t

n
e
v
e
r

"

f
"
m
a
d
e
,

{
c
a
u
g
h
t
}

t
i
m
e
s
,

a
f
t
e
r

b
e
i
n
g

t
o
l
d

t
o

u
s
e

i
t
s

t
o
o
l
s

"

f
"
[
m
o
d
e
l

{
m
o
d
e
l
_
i
d

o
r

'
u
n
k
n
o
w
n
'
}
;

s
e
s
s
i
o
n

{
s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
}
]
"

)

s
e
l
f
.
s
t
a
t
e

=

"
f
a
i
l
e
d
"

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
p
e
r
s
i
s
t
_
f
a
i
l
u
r
e
(

d
e
t
a
i
l
,

l
i
s
t
(
s
e
l
f
.
_
f
u
l
l
_
h
i
s
t
o
r
y

o
r

h
i
s
t
o
r
y

o
r

[
]
)
,

N
o
n
e
,

p
r
o
m
p
t

)

s
e
l
f
.
d
e
t
a
i
l

=

d
e
t
a
i
l

l
o
g
g
e
r
.
e
r
r
o
r
(
"
t
u
r
n

F
A
I
L
E
D
:

{
}
"
,

d
e
t
a
i
l
)

s
e
l
f
.
o
u
t
c
o
m
e

=

{
"
k
i
n
d
"
:

"
r
u
n
"
,

"
d
e
t
a
i
l
"
:

d
e
t
a
i
l
,

"
s
u
c
c
e
s
s
"
:

F
a
l
s
e
}

r
e
t
u
r
n

_
G
A
T
E
_
F
A
I
L
E
D

a
s
y
n
c

d
e
f

_
a
p
p
l
y
_
w
o
r
k
i
n
g
_
h
i
s
t
o
r
y
(
s
e
l
f
,

h
i
s
t
o
r
y
:

A
n
y

=

N
o
n
e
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
G
i
v
e

t
h
e

m
o
d
e
l

t
h
e

s
t
o
r
e
d

w
o
r
k
i
n
g

v
i
e
w
,

k
e
e
p

t
h
e

o
r
i
g
i
n
a
l
s
.

`
`
h
i
s
t
o
r
y
`
`

i
s

t
h
e

e
x
p
l
i
c
i
t

m
e
s
s
a
g
e

l
i
s
t

a

c
a
l
l
e
r

p
a
s
s
e
d

(
t
h
e

m
e
s
s
a
g
e
_
h
i
s
t
o
r
y

p
a
t
h
)
;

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

p
a
t
h

r
e
a
d
s

t
h
e

l
o
a
d
e
d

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

i
n
s
t
e
a
d
.

T
h
e

r
e
c
o
r
d

i
s

a
u
t
h
o
r
i
t
a
t
i
v
e

a
n
d

h
o
l
d
s

e
v
e
r
y

o
r
i
g
i
n
a
l
;

t
h
e

w
o
r
k
i
n
g

h
i
s
t
o
r
y

i
s

t
h
e

d
e
r
i
v
e
d

v
i
e
w

t
h
e

l
a
s
t

p
a
s
s

e
n
d
e
d

o
n

(
s
u
m
m
a
r
y
,

r
e
c
e
i
p
t
s

a
n
d

r
e
t
a
i
n
e
d

t
a
i
l
)
.

W
h
e
n

o
n
e

i
s

s
t
o
r
e
d
,

t
h
e

m
o
d
e
l

g
e
t
s

e
x
a
c
t
l
y

t
h
o
s
e

m
e
s
s
a
g
e
s
,

w
i
t
h
o
u
t

r
e
-
s
u
m
m
a
r
i
z
i
n
g

t
h
e

r
e
c
o
r
d
.

W
h
e
n

i
t

i
s

m
i
s
s
i
n
g

o
r

u
n
r
e
a
d
a
b
l
e
,

t
h
e

m
o
d
e
l

s
e
e
s

t
h
e

f
u
l
l

r
e
c
o
r
d

a
n
d

t
h
e

n
e
x
t

c
o
m
p
a
c
t
i
o
n

r
e
b
u
i
l
d
s

t
h
e

v
i
e
w
.

T
h
e

o
r
i
g
i
n
a
l
s

t
h
i
s

r
u
n

s
t
a
r
t
e
d

f
r
o
m

a
r
e

p
i
n
n
e
d

a
s

`
`
_
f
u
l
l
_
h
i
s
t
o
r
y
`
`

e
i
t
h
e
r

w
a
y
;

t
h
a
t

i
s

w
h
a
t

g
e
t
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
.

A

p
a
r
k
/
r
e
s
u
m
e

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

r
e
-
e
n
t
e
r
s

h
e
r
e
,

a
n
d

a
p
p
l
y
i
n
g

t
h
e

v
i
e
w

t
w
i
c
e

w
o
u
l
d

n
e
s
t

i
t

—

s
o

i
t

h
a
p
p
e
n
s

o
n
c
e

p
e
r

r
u
n
.

"
"
"

i
f

s
e
l
f
.
_
w
o
r
k
i
n
g
_
v
i
e
w
_
a
p
p
l
i
e
d
:

i
f

s
e
l
f
.
_
f
u
l
l
_
h
i
s
t
o
r
y

i
s

N
o
n
e

a
n
d

s
e
l
f
.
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

s
e
l
f
.
_
f
u
l
l
_
h
i
s
t
o
r
y

=

l
i
s
t
(
s
e
l
f
.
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
.
m
e
s
s
a
g
e
s
)

r
e
t
u
r
n

s
e
l
f
.
_
w
o
r
k
i
n
g
_
v
i
e
w
_
a
p
p
l
i
e
d

=

T
r
u
e

c
o
n
v

=

s
e
l
f
.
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

i
f

c
o
n
v

i
s

N
o
n
e
:

#

N
o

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

t
o

r
e
-
v
i
e
w
:

t
h
e

p
l
a
i
n

m
e
s
s
a
g
e

l
i
s
t

(
i
f

#

a
n
y
)

i
s

t
h
e

o
r
i
g
i
n
a
l
s
,

a
n
d

t
h
e

m
o
d
e
l

s
e
e
s

i
t

a
s
-
i
s
.

s
e
l
f
.
_
f
u
l
l
_
h
i
s
t
o
r
y

=

l
i
s
t
(
h
i
s
t
o
r
y
)

i
f

h
i
s
t
o
r
y

e
l
s
e

[
]

r
e
t
u
r
n

o
r
i
g
i
n
a
l
s

=

l
i
s
t
(
c
o
n
v
.
m
e
s
s
a
g
e
s
)

s
e
l
f
.
_
f
u
l
l
_
h
i
s
t
o
r
y

=

l
i
s
t
(
o
r
i
g
i
n
a
l
s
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
_
s
t
o
r
e

s
t
o
r
e

=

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
_
s
t
o
r
e
.
g
e
t
_
s
t
o
r
e
(
s
e
l
f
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

v
i
e
w

=

a
w
a
i
t

s
t
o
r
e
.
w
o
r
k
i
n
g
_
h
i
s
t
o
r
y
(
s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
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

v
i
e
w

r
e
a
d

m
u
s
t

n
o
t

b
r
e
a
k

t
h
e

t
u
r
n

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
w
o
r
k
i
n
g

h
i
s
t
o
r
y

r
e
a
d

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

r
e
t
u
r
n

i
f

v
i
e
w

i
s

N
o
n
e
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

i
m
p
o
r
t

C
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
e
l
f
.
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

=

C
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
(

m
e
s
s
a
g
e
s
=
v
i
e
w
,

u
s
a
g
e
=
c
o
n
v
.
u
s
a
g
e
,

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
_
i
d
=
c
o
n
v
.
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
_
i
d
,

d
e
f
e
r
r
e
d
_
t
o
o
l
_
r
e
q
u
e
s
t
s
=
c
o
n
v
.
d
e
f
e
r
r
e
d
_
t
o
o
l
_
r
e
q
u
e
s
t
s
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
w
o
r
k
i
n
g

h
i
s
t
o
r
y

a
p
p
l
i
e
d

f
o
r

{
}
:

{
}

m
e
s
s
a
g
e
s

r
e
p
l
a
c
e

{
}

o
r
i
g
i
n
a
l
s
"
,

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
,

l
e
n
(
v
i
e
w
)
,

l
e
n
(
o
r
i
g
i
n
a
l
s
)
,

)

d
e
f

_
c
a
r
r
y
_
i
n
t
o
_
n
e
x
t
_
p
a
s
s
(
s
e
l
f
,

k
w
a
r
g
s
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
C
l
o
s
e

t
h
e

f
i
n
i
s
h
e
d

p
a
s
s

a
n
d

c
a
r
r
y

i
t

i
n
t
o

t
h
e

n
e
x
t

o
n
e
.

A

m
e
s
s
a
g
e

s
e
n
t

w
h
i
l
e

a

p
a
s
s

r
a
n

i
s

s
t
e
e
r
i
n
g
,

a
n
d

i
t

i
s

n
o
t

a
n

i
n
t
e
r
r
u
p
t
i
o
n
:

i
t

w
a
i
t
s

f
o
r

t
h
e

b
o
u
n
d
a
r
y

a
n
d

t
h
e

w
o
r
k

c
o
n
t
i
n
u
e
s
.

I
t

u
s
e
d

t
o

b
e

d
r
a
i
n
e
d

o
n
l
y

a
t

a

p
a
r
k
,

s
o

a

m
e
s
s
a
g
e

s
e
n
t

m
i
d
-
p
a
s
s

w
a
s

d
r
o
p
p
e
d

o
u
t
r
i
g
h
t

w
h
e
n

t
h
e

t
u
r
n

e
n
d
e
d

n
o
r
m
a
l
l
y

-

t
h
e

u
s
e
r
'
s

w
o
r
d
s

s
i
m
p
l
y

n
o
t

h
a
p
p
e
n
i
n
g
,

w
h
i
c
h

r
e
a
d
s

a
s

t
h
e

r
u
n

h
a
v
i
n
g

i
g
n
o
r
e
d

t
h
e
m
.

T
h
e

p
a
s
s

i
s

f
i
n
i
s
h
e
d

(
s
o

i
t
s

m
e
s
s
a
g
e
s

a
n
d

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

a
r
e

c
u
r
r
e
n
t
)

a
n
d

t
h
e

r
u
n

k
w
a
r
g
s

a
r
e

r
e
-
p
o
i
n
t
e
d

a
t

w
h
a
t

i
t

p
r
o
d
u
c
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

a
s

t
h
e

r
e
s
u
m
e

p
a
t
h

d
o
e
s
.

:
p
a
r
a
m

k
w
a
r
g
s
:

T
h
e

r
u
n
'
s

k
e
y
w
o
r
d

a
r
g
u
m
e
n
t
s
,

u
p
d
a
t
e
d

i
n

p
l
a
c
e
.

"
"
"

i
f

s
e
l
f
.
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

k
w
a
r
g
s
[
"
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
"
]

=

s
e
l
f
.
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

e
l
s
e
:

k
w
a
r
g
s
[
"
m
e
s
s
a
g
e
_
h
i
s
t
o
r
y
"
]

=

l
i
s
t
(
s
e
l
f
.
h
i
s
t
o
r
y
)

s
e
l
f
.
s
t
a
t
e

=

"
r
u
n
n
i
n
g
"

a
s
y
n
c

d
e
f

_
f
i
n
i
s
h
_
p
a
s
s
(
s
e
l
f
,

r
e
s
u
l
t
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
T
a
k
e

t
h
e

p
a
s
s
'
s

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
,

p
e
r
s
i
s
t

i
t
,

a
n
d

k
e
e
p

t
h
e

r
u
n

r
e
s
u
m
a
b
l
e
.

T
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

i
s

w
h
a
t

a

l
a
t
e
r

p
a
s
s

-

o
r

a
n
o
t
h
e
r

p
r
o
c
e
s
s

a
f
t
e
r

a

r
e
s
t
a
r
t

-

c
o
n
t
i
n
u
e
s

f
r
o
m
,

s
o

t
h
e

p
a
s
s
'
s

u
s
a
g
e

a
n
d

t
h
e

c
a
l
l
s

i
t

i
s

p
a
r
k
e
d

o
n

r
i
d
e

t
h
e

r
e
c
o
r
d
,

n
o
t

j
u
s
t

t
h
i
s

o
b
j
e
c
t
'
s

m
e
m
o
r
y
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
e
m

a

r
e
s
t
a
r
t

l
e
a
v
e
s

a

p
a
r
k
e
d

r
u
n

w
i
t
h

n
o

r
e
c
o
r
d

t
h
a
t

i
t

w
a
s

w
a
i
t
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

c
a
r
d

i
s

g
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

r
e
s
u
l
t
:

T
h
e

a
g
e
n
t

r
e
s
u
l
t

w
h
o
s
e

m
e
s
s
a
g
e
s

e
n
d

t
h
i
s

p
a
s
s
.

"
"
"

a
l
l
_
m
e
s
s
a
g
e
s
_
l
i
s
t

=

l
i
s
t
(
g
e
t
a
t
t
r
(
r
e
s
u
l
t
,

"
a
l
l
_
m
e
s
s
a
g
e
s
"
,

l
i
s
t
)
(
)
)

#

`
`
a
l
l
_
m
e
s
s
a
g
e
s
`
`

i
s

t
h
e

p
o
s
t
-
c
o
m
p
a
c
t
i
o
n

v
i
e
w
:

a

p
a
s
s

i
n

w
h
i
c
h

#

c
o
m
p
a
c
t
i
o
n

f
i
r
e
d

r
e
t
u
r
n
s

t
h
e

s
u
m
m
a
r
y

a
n
d

t
h
e

k
e
p
t

t
a
i
l
,

n
o
t

t
h
e

#

o
r
i
g
i
n
a
l
s
.

T
h
e

r
e
c
o
r
d

a
n
d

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

m
u
s
t

r
e
c
e
i
v
e

t
h
e

#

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

a
s

i
t

a
c
t
u
a
l
l
y

h
a
p
p
e
n
e
d
:

e
v
e
r
y
t
h
i
n
g

b
e
f
o
r
e

t
h
i
s

#

p
a
s
s
,

p
l
u
s

t
h
i
s

p
a
s
s
'
s

o
w
n

m
e
s
s
a
g
e
s
.

`
`
n
e
w
_
m
e
s
s
a
g
e
s
`
`

i
s

#

e
x
a
c
t
l
y

t
h
o
s
e
,

w
h
a
t
e
v
e
r

t
h
e

c
o
m
p
a
c
t
i
o
n

v
i
e
w

l
o
o
k
s

l
i
k
e
.

n
e
w
_
m
e
s
s
a
g
e
s

=

l
i
s
t
(
g
e
t
a
t
t
r
(
r
e
s
u
l
t
,

"
n
e
w
_
m
e
s
s
a
g
e
s
"
,

l
i
s
t
)
(
)

o
r

(
)
)

p
r
i
o
r

=

(

s
e
l
f
.
_
f
u
l
l
_
h
i
s
t
o
r
y

i
f

s
e
l
f
.
_
f
u
l
l
_
h
i
s
t
o
r
y

i
s

n
o
t

N
o
n
e

e
l
s
e

l
i
s
t
(
s
e
l
f
.
h
i
s
t
o
r
y
)

)

s
e
l
f
.
_
f
u
l
l
_
h
i
s
t
o
r
y

=

[
*
p
r
i
o
r
,

*
n
e
w
_
m
e
s
s
a
g
e
s
]

s
e
l
f
.
h
i
s
t
o
r
y

=

a
l
l
_
m
e
s
s
a
g
e
s
_
l
i
s
t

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

=

g
e
t
a
t
t
r
(
r
e
s
u
l
t
,

"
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
"
,

N
o
n
e
)

i
f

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

s
e
l
f
.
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

=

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
p
e
r
s
i
s
t
_
s
t
a
t
e
(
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
p
e
r
s
i
s
t
(
)

#

P
e
r
s
i
s
t

t
h
e

m
o
d
e
l
'
s

v
i
e
w

a
f
t
e
r

e
v
e
r
y

p
a
s
s
,

n
o
t

o
n
l
y

o
n

t
h
e

p
a
s
s

#

t
h
a
t

c
o
m
p
a
c
t
e
d
:

t
h
e

n
e
x
t

t
u
r
n

(
a
l
s
o

a
f
t
e
r

a

r
e
s
t
a
r
t
)

t
h
e
n

s
t
a
r
t
s

#

f
r
o
m

e
x
a
c
t
l
y

t
h
e
s
e

m
e
s
s
a
g
e
s
,

a
n
d

a

p
a
s
s

t
h
a
t

o
n
l
y

a
p
p
e
n
d
e
d

t
u
r
n
s

#

c
a
r
r
i
e
s

t
h
e
m

o
n
t
o

t
h
e

s
t
o
r
e
d

v
i
e
w
.

T
h
e

r
e
c
o
r
d

a
b
o
v
e

s
t
a
y
s

#

o
r
i
g
i
n
a
l
s
-
o
n
l
y
.

B
e
s
t

e
f
f
o
r
t
:

l
o
s
i
n
g

t
h
e

v
i
e
w

c
o
s
t
s

a

r
e
-
s
u
m
m
a
r
y
,

#

n
e
v
e
r

a

m
e
s
s
a
g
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
_
s
t
o
r
e

s
t
o
r
e

=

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
_
s
t
o
r
e
.
g
e
t
_
s
t
o
r
e
(
s
e
l
f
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

i
f

a
w
a
i
t

s
t
o
r
e
.
s
a
v
e
_
w
o
r
k
i
n
g
_
h
i
s
t
o
r
y
(

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
,

a
l
l
_
m
e
s
s
a
g
e
s
_
l
i
s
t

)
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
w
o
r
k
i
n
g

h
i
s
t
o
r
y

p
e
r
s
i
s
t
e
d

f
o
r

{
}
:

{
}

m
e
s
s
a
g
e
s
"
,

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
,

l
e
n
(
a
l
l
_
m
e
s
s
a
g
e
s
_
l
i
s
t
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

t
h
e

v
i
e
w

m
u
s
t

n
e
v
e
r

b
r
e
a
k

t
h
e

t
u
r
n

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
w
o
r
k
i
n
g

h
i
s
t
o
r
y

p
e
r
s
i
s
t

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

a
s
y
n
c

d
e
f

_
p
e
r
s
i
s
t
_
s
t
a
t
e
(
s
e
l
f
,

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
C
a
r
r
y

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

u
s
a
g
e

a
n
d

p
a
r
k
e
d

c
a
l
l
s

o
n
t
o

t
h
e

r
e
c
o
r
d
.

:
p
a
r
a
m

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
:

T
h
e

p
a
s
s
'
s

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
.

"
"
"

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
_
s
t
o
r
e

s
t
o
r
e

=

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
_
s
t
o
r
e
.
g
e
t
_
s
t
o
r
e
(
s
e
l
f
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

a
w
a
i
t

s
t
o
r
e
.
s
a
v
e
_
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
_
s
t
a
t
e
(
s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
,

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
a
t
e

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

a
s
y
n
c

d
e
f

_
p
e
r
s
i
s
t
(
s
e
l
f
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
i
t
e

t
h
e

p
a
s
s
'
s

m
e
s
s
a
g
e
s

t
o

t
h
e

s
t
o
r
e
,

s
o

a

r
e
l
o
a
d

r
e
b
u
i
l
d
s

i
t
.

T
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

r
e
c
o
r
d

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
;

t
h
e

J
S
O
N
L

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

i
s

t
h
e

a
p
p
e
n
d
-
o
n
l
y

c
o
p
y

b
e
s
i
d
e

i
t
.

B
o
t
h

a
r
e

f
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

a

s
t
o
r
e

h
i
c
c
u
p

m
u
s
t

n
e
v
e
r

e
n
d

a

t
u
r
n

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

r
a
n
.

"
"
"

p
e
r
s
i
s
t

=

(

s
e
l
f
.
_
f
u
l
l
_
h
i
s
t
o
r
y

i
f

s
e
l
f
.
_
f
u
l
l
_
h
i
s
t
o
r
y

i
s

n
o
t

N
o
n
e

e
l
s
e

s
e
l
f
.
h
i
s
t
o
r
y

)

i
f

n
o
t

p
e
r
s
i
s
t
:

r
e
t
u
r
n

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

(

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
_
s
t
o
r
e
,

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
s
,

)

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
.
p
r
o
j
e
c
t
s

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
p
r
o
j
e
c
t

r
o
o
t

=

s
e
l
f
.
r
o
o
t
_
d
i
r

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
s
.
a
p
p
e
n
d
_
n
e
w
_
m
e
s
s
a
g
e
s
(

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
,

r
e
s
o
l
v
e
_
p
r
o
j
e
c
t
(
r
o
o
t
)
,

p
e
r
s
i
s
t

)

s
t
o
r
e

=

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
_
s
t
o
r
e
.
g
e
t
_
s
t
o
r
e
(
r
o
o
t
)

a
w
a
i
t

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
_
s
t
o
r
e
.
r
e
c
o
r
d
_
t
u
r
n
(

s
t
o
r
e
,

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
,

p
e
r
s
i
s
t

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
s
e
s
s
i
o
n

p
e
r
s
i
s
t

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

a
s
y
n
c

d
e
f

_
p
e
r
s
i
s
t
_
f
a
i
l
u
r
e
(

s
e
l
f
,

d
e
t
a
i
l
:

s
t
r
,

p
r
i
o
r
:

l
i
s
t
[
A
n
y
]
,

e
x
c
:

B
a
s
e
E
x
c
e
p
t
i
o
n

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

p
r
o
m
p
t
:

s
t
r

=

"
"
,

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
i
t
e

t
h
e

t
u
r
n

t
h
a
t

f
a
i
l
e
d
,

s
o

a

r
e
l
o
a
d

s
t
i
l
l

s
h
o
w
s

i
t
.

A

p
a
s
s

t
h
a
t

d
i
e
s

m
i
d
-
s
t
r
e
a
m

w
r
i
t
e
s

n
o
t
h
i
n
g
:

`
`
_
f
i
n
i
s
h
_
p
a
s
s
`
`

i
s

n
e
v
e
r

r
e
a
c
h
e
d
,

s
o

t
h
e

s
t
o
r
e

h
o
l
d
s

o
n
l
y

t
h
e

t
u
r
n
s

b
e
f
o
r
e

i
t

a
n
d

t
h
e

u
s
e
r
'
s

m
e
s
s
a
g
e

a
n
d

t
h
e

p
a
r
t
i
a
l

a
n
s
w
e
r

e
x
i
s
t

n
o
w
h
e
r
e

b
u
t

t
h
e

b
r
o
w
s
e
r
.

R
e
l
o
a
d
i
n
g

t
h
e
n

s
h
o
w
s

a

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

t
h
a
t

s
k
i
p
s

t
h
e

t
u
r
n

-

t
h
e

d
i
s
a
p
p
e
a
r
a
n
c
e

t
h
i
s

f
i
x
e
s
.

T
h
e

l
i
b
r
a
r
y
'
s

o
w
n

r
e
c
o
r
d

o
f

t
h
e

r
u
n

c
o
m
e
s

f
i
r
s
t
:

a
n

`
`
A
g
e
n
t
R
u
n
E
r
r
o
r
`
`

-

a

m
o
d
e
l

A
P
I

e
r
r
o
r
,

a

u
s
a
g
e

l
i
m
i
t

-

c
a
r
r
i
e
s

t
h
e

r
u
n
'
s

`
`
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
`
`
,

i
n
c
l
u
d
i
n
g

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
t

w
a
s

c
u
t

o
f
f

i
n

t
h
e

m
i
d
d
l
e

o
f

w
i
t
h

`
`
s
t
a
t
e
=
'
i
n
t
e
r
r
u
p
t
e
d
'
`
`
.

T
h
a
t

i
s

t
h
e

t
u
r
n

a
s

i
t

a
c
t
u
a
l
l
y

h
a
p
p
e
n
e
d
,

s
o

i
t

i
s

w
h
a
t

g
e
t
s

s
t
o
r
e
d
,

a
n
d

t
h
e

f
a
i
l
u
r
e

n
o
t
e

i
s

a
p
p
e
n
d
e
d

t
o

i
t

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
p
l
a
c
i
n
g

i
t
.

O
n
l
y

a
n

e
x
c
e
p
t
i
o
n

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

n
o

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

r
e
b
u
i
l
d
i
n
g

t
h
e

u
s
e
r
'
s

m
e
s
s
a
g
e

f
r
o
m

t
h
e

p
r
o
m
p
t

a
n
d

c
l
o
s
i
n
g

w
i
t
h

t
h
e

n
o
t
e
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
.

A

s
t
o
r
e

h
i
c
c
u
p

h
e
r
e

m
u
s
t

n
o
t

m
a
s
k

t
h
e

e
x
c
e
p
t
i
o
n

t
h
a
t

i
s

a
l
r
e
a
d
y

b
e
i
n
g

r
e
p
o
r
t
e
d
.

:
p
a
r
a
m

d
e
t
a
i
l
:

W
h
y

t
h
e

t
u
r
n

f
a
i
l
e
d
,

n
a
m
e
d

b
y

`
`
_
f
a
i
l
u
r
e
_
d
e
t
a
i
l
`
`
.

:
p
a
r
a
m

p
r
i
o
r
:

T
h
e

m
e
s
s
a
g
e
s

t
h
i
s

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
d

f
r
o
m
.

:
p
a
r
a
m

e
x
c
:

T
h
e

e
x
c
e
p
t
i
o
n

t
h
a
t

e
n
d
e
d

t
h
e

t
u
r
n
,

w
h
e
n

i
t

m
a
y

c
a
r
r
y

t
h
e

r
u
n
'
s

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
m
p
t
:

T
h
e

u
s
e
r
'
s

m
e
s
s
a
g
e
,

f
o
r

t
h
e

f
a
l
l
b
a
c
k
.

"
"
"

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
.
m
e
s
s
a
g
e
s

i
m
p
o
r
t

M
o
d
e
l
R
e
q
u
e
s
t
,

U
s
e
r
P
r
o
m
p
t
P
a
r
t

#

T
h
e

r
u
n
'
s

o
w
n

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
:

e
v
e
r
y
t
h
i
n
g

i
t

d
i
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

#

f
a
i
l
u
r
e
,

p
a
r
t
i
a
l

r
e
s
p
o
n
s
e

i
n
c
l
u
d
e
d
.

W
h
e
n

t
h
e

p
a
s
s

r
e
a
c
h
e
d

a

#

c
o
m
p
a
c
t
i
o
n
,

t
h
e

p
a
r
t
i
a
l

I
S

t
h
e

c
o
m
p
a
c
t
e
d

v
i
e
w

-

t
h
e

o
r
i
g
i
n
a
l
s

#

i
t

s
t
a
n
d
s

f
o
r

a
r
e

n
o
t

i
n
s
i
d
e

i
t
.

P
e
r
s
i
s
t
i
n
g

i
t

o
v
e
r

`
`
p
r
i
o
r
`
`

#

(
t
h
e

r
e
c
o
r
d
e
d

o
r
i
g
i
n
a
l
s
)

w
o
u
l
d

l
o
s
e

t
h
e
m
,

s
o

t
h
e

o
r
i
g
i
n
a
l
s

#

a
l
w
a
y
s

w
i
n
;

t
h
e

p
a
r
t
i
a
l

o
n
l
y

c
o
n
t
r
i
b
u
t
e
s

i
t
s

o
w
n

t
a
i
l
.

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
x
c
,

"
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
x
c

e
l
s
e

N
o
n
e

p
a
r
t
i
a
l

=

l
i
s
t
(
g
e
t
a
t
t
r
(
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
,

"
m
e
s
s
a
g
e
s
"
,

N
o
n
e
)

o
r

[
]
)

p
r
e
_
p
a
s
s

=

l
i
s
t
(
s
e
l
f
.
h
i
s
t
o
r
y

o
r

[
]
)

i
f

p
a
r
t
i
a
l

a
n
d

_
s
t
a
r
t
s
_
w
i
t
h
(
p
a
r
t
i
a
l
,

p
r
e
_
p
a
s
s
)
:

m
e
s
s
a
g
e
s

=

[

*
p
r
i
o
r
,

*
p
a
r
t
i
a
l
[
l
e
n
(
p
r
e
_
p
a
s
s
)

:
]
,

_
f
a
i
l
e
d
_
t
u
r
n
_
n
o
t
e
(
d
e
t
a
i
l
)
,

]

e
l
i
f

p
a
r
t
i
a
l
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
t
u
r
n

f
a
i
l
e
d

a
f
t
e
r

a

c
o
m
p
a
c
t
i
o
n
;

p
e
r
s
i
s
t
i
n
g

t
h
e

r
e
c
o
r
d
e
d

"

"
h
i
s
t
o
r
y

p
l
u
s

t
h
e

f
a
i
l
u
r
e

n
o
t
e
,

n
o
t

t
h
e

c
o
m
p
a
c
t
e
d

v
i
e
w
"

)

m
e
s
s
a
g
e
s

=

l
i
s
t
(
p
r
i
o
r
)

i
f

p
r
o
m
p
t
:

m
e
s
s
a
g
e
s
.
a
p
p
e
n
d
(

M
o
d
e
l
R
e
q
u
e
s
t
(
p
a
r
t
s
=
[
U
s
e
r
P
r
o
m
p
t
P
a
r
t
(
c
o
n
t
e
n
t
=
p
r
o
m
p
t
)
]
)

)

m
e
s
s
a
g
e
s
.
a
p
p
e
n
d
(
_
f
a
i
l
e
d
_
t
u
r
n
_
n
o
t
e
(
d
e
t
a
i
l
)
)

e
l
s
e
:

m
e
s
s
a
g
e
s

=

l
i
s
t
(
p
r
i
o
r
)

i
f

p
r
o
m
p
t
:

m
e
s
s
a
g
e
s
.
a
p
p
e
n
d
(

M
o
d
e
l
R
e
q
u
e
s
t
(
p
a
r
t
s
=
[
U
s
e
r
P
r
o
m
p
t
P
a
r
t
(
c
o
n
t
e
n
t
=
p
r
o
m
p
t
)
]
)

)

m
e
s
s
a
g
e
s
.
a
p
p
e
n
d
(
_
f
a
i
l
e
d
_
t
u
r
n
_
n
o
t
e
(
d
e
t
a
i
l
)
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

(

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
_
s
t
o
r
e
,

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
s
,

)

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
.
p
r
o
j
e
c
t
s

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
p
r
o
j
e
c
t

r
o
o
t

=

s
e
l
f
.
r
o
o
t
_
d
i
r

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
s
.
a
p
p
e
n
d
_
n
e
w
_
m
e
s
s
a
g
e
s
(

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
,

r
e
s
o
l
v
e
_
p
r
o
j
e
c
t
(
r
o
o
t
)
,

m
e
s
s
a
g
e
s

)

s
t
o
r
e

=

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
_
s
t
o
r
e
.
g
e
t
_
s
t
o
r
e
(
r
o
o
t
)

a
w
a
i
t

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
_
s
t
o
r
e
.
r
e
c
o
r
d
_
t
u
r
n
(

s
t
o
r
e
,

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
,

m
e
s
s
a
g
e
s

)

l
o
g
g
e
r
.
e
r
r
o
r
(

"
f
a
i
l
e
d

t
u
r
n

p
e
r
s
i
s
t
e
d

f
o
r

t
h
e

r
e
c
o
r
d
:

{
}
"
,

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d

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

s
t
o
r
e
_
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

#

T
h
e

o
r
i
g
i
n
a
l

f
a
i
l
u
r
e

i
s

t
h
e

n
e
w
s
;

t
h
i
s

o
n
e

i
s

s
e
c
o
n
d
a
r
y
,

#

b
u
t

i
t

i
s

s
t
i
l
l

l
o
g
g
e
d
,

b
e
c
a
u
s
e

a

t
u
r
n

t
h
a
t

c
a
n
n
o
t

b
e

#

w
r
i
t
t
e
n

a
t

a
l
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

l
o
s
s
.

l
o
g
g
e
r
.
e
x
c
e
p
t
i
o
n
(

"
f
a
i
l
e
d

t
u
r
n

c
o
u
l
d

N
O
T

b
e

p
e
r
s
i
s
t
e
d
:

{
}

(
{
}
)
"
,

s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
,

s
t
o
r
e
_
e
x
c
,

)

d
e
f

_
r
e
s
u
m
e
_
p
a
y
l
o
a
d
(
s
e
l
f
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

A
n
y
]
:

"
"
"
W
h
a
t

t
h
e

r
e
s
u
m
e

c
a
r
r
i
e
s
:

a
p
p
r
o
v
a
l
s
,

a
n
d

r
e
s
u
l
t
s

f
o
r

q
u
e
s
t
i
o
n
s
.

R
e
a
d

f
r
o
m

t
h
e

a
n
s
w
e
r
s

t
h
e

r
u
n

t
o
o
k
,

n
o
t

f
r
o
m

t
h
e

p
a
r
k
e
d

m
a
p
:

t
a
k
i
n
g

t
h
e
m

c
l
e
a
r
s

i
t
,

a
n
d

t
h
e

r
e
s
u
m
e

m
u
s
t

s
t
i
l
l

c
a
r
r
y

t
h
e
m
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
{
"
a
p
p
r
o
v
a
l
s
"
:

{
.
.
.
}
,

"
c
a
l
l
s
"
:

{
.
.
.
}
}
`
`

—

e
a
c
h

k
e
y
e
d

b
y

t
o
o
l

c
a
l
l

i
d
,

r
e
a
d
y

f
o
r

`
`
D
e
f
e
r
r
e
d
T
o
o
l
R
e
s
u
l
t
s
`
`
.

"
"
"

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
.
t
o
o
l
s

i
m
p
o
r
t

T
o
o
l
A
p
p
r
o
v
e
d
,

T
o
o
l
D
e
n
i
e
d

a
p
p
r
o
v
a
l
s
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

r
e
s
u
l
t
s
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

f
o
r

c
a
l
l
_
i
d
,

a
n
s
w
e
r

i
n

s
e
l
f
.
_
a
n
s
w
e
r
s
.
i
t
e
m
s
(
)
:

i
f

a
n
s
w
e
r
.
g
e
t
(
"
k
i
n
d
"
)

=
=

"
a
n
s
w
e
r
"
:

#

A

q
u
e
s
t
i
o
n
'
s

a
n
s
w
e
r

i
s

t
h
e

t
o
o
l
'
s

r
e
s
u
l
t
,

n
o
t

a

d
e
c
i
s
i
o
n
.

r
e
s
u
l
t
s
[
c
a
l
l
_
i
d
]

=

a
n
s
w
e
r
.
g
e
t
(
"
r
e
s
u
l
t
"
)

c
o
n
t
i
n
u
e

r
e
a
s
o
n

=

a
n
s
w
e
r
.
g
e
t
(
"
r
e
a
s
o
n
"
)

i
f

a
n
s
w
e
r
.
g
e
t
(
"
a
p
p
r
o
v
e
d
"
)
:

a
p
p
r
o
v
a
l
s
[
c
a
l
l
_
i
d
]

=

T
o
o
l
A
p
p
r
o
v
e
d
(
)

e
l
i
f

r
e
a
s
o
n
:

a
p
p
r
o
v
a
l
s
[
c
a
l
l
_
i
d
]

=

T
o
o
l
D
e
n
i
e
d
(
m
e
s
s
a
g
e
=
s
t
r
(
r
e
a
s
o
n
)
)

e
l
s
e
:

a
p
p
r
o
v
a
l
s
[
c
a
l
l
_
i
d
]

=

T
o
o
l
D
e
n
i
e
d
(

m
e
s
s
a
g
e
=
_
f
a
l
l
b
a
c
k
_
d
e
n
i
a
l
(
a
n
s
w
e
r
)

)

r
e
t
u
r
n

{
"
a
p
p
r
o
v
a
l
s
"
:

a
p
p
r
o
v
a
l
s
,

"
c
a
l
l
s
"
:

r
e
s
u
l
t
s
}

a
s
y
n
c

d
e
f

_
a
w
a
i
t
_
p
a
r
k
(

s
e
l
f
,

a
g
e
n
t
:

A
n
y
,

r
e
s
u
l
t
:

A
n
y
,

p
a
r
e
n
t
_
p
e
n
d
i
n
g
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

k
w
a
r
g
s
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
,

)

-
>

b
o
o
l
:

"
"
"
H
o
l
d

a

d
e
f
e
r
r
e
d

p
a
s
s

u
n
t
i
l

t
h
e

u
s
e
r

d
e
c
i
d
e
s
,

t
h
e
n

a
r
m

i
t
s

r
e
s
u
m
e
.

A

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

c
a
l
l

m
a
y

b
e

c
a
r
r
y
i
n
g

a

p
e
e
r
'
s

o
w
n

p
a
r
k
:

t
h
e

l
i
b
r
a
r
y

r
a
i
s
e
s

t
h
e

p
e
e
r
'
s

s
u
s
p
e
n
s
i
o
n

i
n
t
o

t
h
i
s

r
u
n

k
e
y
e
d

b
y

t
h
e

p
a
r
e
n
t
'
s

t
a
s
k

i
d
,

a
n
d

t
h
e

p
e
e
r
'
s

r
e
a
l

c
a
l
l
s

s
i
t

o
n

i
t
s

t
a
s
k

h
a
n
d
l
e
.

T
h
o
s
e

c
a
l
l
s

a
r
e

t
h
e

p
e
n
d
i
n
g

o
n
e
s

t
h
e
n
,

a
n
d

t
h
e

p
e
e
r

i
s

r
e
s
u
m
e
d

o
n

t
h
e

a
n
s
w
e
r

-

a
p
p
r
o
v
i
n
g

t
h
e

p
a
r
e
n
t
'
s

s
y
n
t
h
e
s
i
z
e
d

c
a
l
l

w
o
u
l
d

o
n
l
y

r
e
-
e
x
e
c
u
t
e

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

a
n
d

r
e
-
p
a
r
k

i
t
.

:
p
a
r
a
m

a
g
e
n
t
:

T
h
e

a
g
e
n
t

t
h
i
s

p
a
s
s

r
a
n

u
n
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

r
e
s
u
l
t
:

T
h
e

p
a
s
s

r
e
s
u
l
t

t
h
a
t

e
n
d
e
d

o
n

t
h
e

d
e
f
e
r
r
e
d

c
a
l
l
s
.

:
p
a
r
a
m

p
a
r
e
n
t
_
p
e
n
d
i
n
g
:

T
h
e

p
a
s
s
'
s

p
e
n
d
i
n
g

c
a
l
l
s
.

:
p
a
r
a
m

k
w
a
r
g
s
:

T
h
e

p
a
s
s

k
w
a
r
g
s
;

t
h
e

r
e
s
u
m
e

d
e
c
i
s
i
o
n
s

l
a
n
d

h
e
r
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

W
h
e
t
h
e
r

t
h
e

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

(
F
a
l
s
e

w
h
e
n

c
a
n
c
e
l
l
e
d
)
.

"
"
"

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
.
m
e
s
s
a
g
e
s

i
m
p
o
r
t

D
e
f
e
r
r
e
d
T
o
o
l
R
e
s
u
l
t
s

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
f
i
n
i
s
h
_
p
a
s
s
(
r
e
s
u
l
t
)

s
e
l
f
.
_
p
a
r
k
e
d
_
p
e
e
r
s

=

_
a
d
o
p
t
_
d
e
f
e
r
r
e
d
_
p
e
e
r
s
(

s
e
l
f
,

a
g
e
n
t
,

r
e
s
u
l
t
,

p
a
r
e
n
t
_
p
e
n
d
i
n
g

)

s
e
l
f
.
_
p
a
r
k
e
d
_
r
e
s
t

=

{

c
i
d
:

d
e
c

f
o
r

c
i
d
,

d
e
c

i
n

p
a
r
e
n
t
_
p
e
n
d
i
n
g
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

c
i
d

n
o
t

i
n

s
e
l
f
.
_
p
a
r
k
e
d
_
p
e
e
r
s

}

s
e
l
f
.
p
e
n
d
i
n
g

=

_
p
a
r
k
_
p
e
n
d
i
n
g
(
s
e
l
f
)

s
e
l
f
.
s
t
a
t
e

=

"
w
a
i
t
i
n
g
"

s
e
l
f
.
d
e
t
a
i
l

=

"
w
a
i
t
i
n
g

o
n

a
p
p
r
o
v
a
l
"

s
e
l
f
.
r
e
s
u
m
e
d
.
c
l
e
a
r
(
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
r
e
s
u
m
e
d
.
w
a
i
t
(
)

i
f

s
e
l
f
.
c
a
n
c
e
l
l
e
d
:

r
e
t
u
r
n

F
a
l
s
e

d
e
l
i
v
e
r
e
d

=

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
d
r
i
v
e
_
p
a
r
k
e
d
_
p
e
e
r
s
(
)

i
f

d
e
l
i
v
e
r
e
d

i
s

N
o
n
e
:

r
e
t
u
r
n

F
a
l
s
e

a
p
p
r
o
v
a
l
s
,

c
a
l
l
s

=

_
p
a
r
e
n
t
_
r
e
s
u
m
e
_
r
e
s
u
l
t
s
(

s
e
l
f
.
_
r
e
s
u
m
e
_
p
a
y
l
o
a
d
(
)
,

s
e
t
(
s
e
l
f
.
_
p
a
r
k
e
d
_
r
e
s
t
)
,

d
e
l
i
v
e
r
e
d

)

k
w
a
r
g
s
[
"
d
e
f
e
r
r
e
d
_
t
o
o
l
_
r
e
s
u
l
t
s
"
]

=

D
e
f
e
r
r
e
d
T
o
o
l
R
e
s
u
l
t
s
(

a
p
p
r
o
v
a
l
s
=
a
p
p
r
o
v
a
l
s
,

c
a
l
l
s
=
c
a
l
l
s

)

r
e
t
u
r
n

T
r
u
e

a
s
y
n
c

d
e
f

_
d
r
i
v
e
_
p
a
r
k
e
d
_
p
e
e
r
s
(

s
e
l
f
,

i
n
i
t
i
a
l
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

A
n
y
]

|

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
s
u
m
e

e
a
c
h

p
a
r
k
e
d

p
e
e
r

o
n

t
h
e

u
s
e
r
'
s

a
n
s
w
e
r
s
,

u
n
t
i
l

i
t

a
n
s
w
e
r
s
.

E
a
c
h

p
e
e
r

c
o
n
t
i
n
u
e
s

f
r
o
m

t
h
e

m
e
s
s
a
g
e

h
i
s
t
o
r
y

i
t
s

h
a
n
d
l
e

c
a
r
r
i
e
s
,

w
i
t
h

t
h
e

d
e
c
i
s
i
o
n
s

f
o
r

i
t
s

o
w
n

c
a
l
l
s
.

A

p
e
e
r

t
h
a
t

p
a
r
k
s

a
g
a
i
n

(
a

s
e
c
o
n
d

g
a
t
e
d

c
a
l
l
)

r
e
-
p
a
r
k
s

t
h
i
s

r
u
n

o
n

i
t
s

n
e
w

c
a
l
l
s

a
n
d

w
a
i
t
s

f
o
r

t
h
e

n
e
x
t

a
n
s
w
e
r
s
;

a

p
e
e
r

t
h
a
t

f
i
n
i
s
h
e
s

d
e
l
i
v
e
r
s

i
t
s

o
u
t
p
u
t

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

c
a
l
l
'
s

r
e
s
u
l
t
,

w
h
i
c
h

t
h
e

p
a
r
e
n
t

r
e
s
u
m
e

m
e
r
g
e
s

i
n

-

t
h
e

p
a
r
e
n
t

p
a
s
s

n
e
v
e
r

r
e
-
e
x
e
c
u
t
e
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
.

:
p
a
r
a
m

i
n
i
t
i
a
l
:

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
s

f
o
r

p
e
e
r
s

t
h
a
t

f
i
n
i
s
h
e
d

b
e
f
o
r
e

a

d
u
r
a
b
l
e

r
e
s
u
m
e

s
t
a
r
t
e
d
;

m
e
r
g
e
d

i
n

a
s

i
f

t
h
e
y

h
a
d

j
u
s
t

f
i
n
i
s
h
e
d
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
{
p
a
r
e
n
t
_
t
o
o
l
_
c
a
l
l
_
i
d
:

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
}
`
`

f
o
r

t
h
e

p
a
r
e
n
t

r
e
s
u
m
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

t
h
e

r
u
n

w
a
s

c
a
n
c
e
l
l
e
d
.

"
"
"

d
e
l
i
v
e
r
e
d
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

d
i
c
t
(
i
n
i
t
i
a
l

o
r

{
}
)

w
h
i
l
e

s
e
l
f
.
_
p
a
r
k
e
d
_
p
e
e
r
s
:

i
f

s
e
l
f
.
c
a
n
c
e
l
l
e
d
:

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

f
o
r

t
a
s
k
_
i
d
,

p
a
r
k
e
d

i
n

l
i
s
t
(
s
e
l
f
.
_
p
a
r
k
e
d
_
p
e
e
r
s
.
i
t
e
m
s
(
)
)
:

a
n
s
w
e
r
s

=

{

c
i
d
:

s
e
l
f
.
_
a
n
s
w
e
r
s
[
c
i
d
]

f
o
r

c
i
d

i
n

p
a
r
k
e
d
[
"
p
e
n
d
i
n
g
"
]

i
f

c
i
d

i
n

s
e
l
f
.
_
a
n
s
w
e
r
s

}

i
f

l
e
n
(
a
n
s
w
e
r
s
)

<

l
e
n
(
p
a
r
k
e
d
[
"
p
e
n
d
i
n
g
"
]
)
:

c
o
n
t
i
n
u
e

r
e
s
u
l
t
,

e
r
r
o
r

=

a
w
a
i
t

_
r
e
s
u
m
e
_
p
e
e
r
_
o
n
c
e
(

p
a
r
k
e
d
[
"
a
g
e
n
t
"
]
,

p
a
r
k
e
d
[
"
m
e
s
s
a
g
e
s
"
]
,

_
p
e
e
r
_
d
e
f
e
r
r
e
d
_
r
e
s
u
l
t
s
(
a
n
s
w
e
r
s
)
,

_
c
l
o
n
e
_
f
o
r
_
p
e
e
r
(
s
e
l
f
.
d
e
p
s
)
,

p
a
r
k
e
d
.
g
e
t
(
"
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
"
)
,

)

i
f

e
r
r
o
r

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

#

T
h
e

r
e
s
u
m
e

p
a
s
s

i
t
s
e
l
f

f
a
i
l
e
d

—

t
y
p
i
c
a
l
l
y

t
h
e

#

p
a
r
k
e
d

c
a
l
l

n
o

l
o
n
g
e
r

v
a
l
i
d
a
t
e
s
,

s
o

r
e
-
a
n
s
w
e
r
i
n
g

#

w
o
u
l
d

r
e
p
l
a
y

t
h
e

i
d
e
n
t
i
c
a
l

f
a
i
l
u
r
e

f
o
r
e
v
e
r
.

H
a
n
d

#

t
h
e

e
r
r
o
r

b
a
c
k

t
o

t
h
e

p
e
e
r

a
s

t
h
e

c
a
l
l
s
'

r
e
s
u
l
t
s

#

s
o

t
h
e

p
e
e
r

m
o
d
e
l

c
a
n

c
o
r
r
e
c
t

t
h
e

c
a
l
l

a
n
d

p
a
r
k

#

a
g
a
i
n

w
i
t
h

v
a
l
i
d

a
r
g
u
m
e
n
t
s
;

a

s
e
c
o
n
d

f
a
i
l
u
r
e

#

s
e
t
t
l
e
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

a
s

f
a
i
l
e
d

i
n
s
t
e
a
d
.

f
a
i
l
u
r
e
s

=

i
n
t
(
p
a
r
k
e
d
.
g
e
t
(
"
_
r
e
s
u
m
e
_
f
a
i
l
u
r
e
s
"
,

0
)
)

+

1

p
a
r
k
e
d
[
"
_
r
e
s
u
m
e
_
f
a
i
l
u
r
e
s
"
]

=

f
a
i
l
u
r
e
s

i
f

f
a
i
l
u
r
e
s

>

1
:

d
e
l

s
e
l
f
.
_
p
a
r
k
e
d
_
p
e
e
r
s
[
t
a
s
k
_
i
d
]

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
.
t
o
o
l
s

i
m
p
o
r
t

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

d
e
l
i
v
e
r
e
d
[
t
a
s
k
_
i
d
]

=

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
(

f
"
s
u
b
a
g
e
n
t

f
a
i
l
e
d

t
o

r
e
s
u
m
e

i
t
s

w
o
r
k
:

{
e
r
r
o
r
}
"

)

_
s
e
t
t
l
e
_
p
e
e
r
_
h
a
n
d
l
e
(
p
a
r
k
e
d
[
"
h
a
n
d
l
e
"
]
)

c
o
n
t
i
n
u
e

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
.
m
e
s
s
a
g
e
s

i
m
p
o
r
t

D
e
f
e
r
r
e
d
T
o
o
l
R
e
s
u
l
t
s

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
.
t
o
o
l
s

i
m
p
o
r
t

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

c
o
r
r
e
c
t
i
o
n

=

D
e
f
e
r
r
e
d
T
o
o
l
R
e
s
u
l
t
s
(

c
a
l
l
s
=
{

c
i
d
:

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
(

"
T
h
i
s

t
o
o
l

c
a
l
l

c
o
u
l
d

n
o
t

r
u
n
:

"

f
"
{
e
r
r
o
r
}
.

C
o
r
r
e
c
t

t
h
e

c
a
l
l

(
c
h
e
c
k

i
t
s

"

"
a
r
g
u
m
e
n
t

n
a
m
e
s

a
g
a
i
n
s
t

t
h
e

t
o
o
l

s
c
h
e
m
a
)

"

"
a
n
d

t
r
y

a
g
a
i
n
.
"

)

f
o
r

c
i
d

i
n

p
a
r
k
e
d
[
"
p
e
n
d
i
n
g
"
]

}

)

r
e
s
u
l
t
,

e
r
r
o
r

=

a
w
a
i
t

_
r
e
s
u
m
e
_
p
e
e
r
_
o
n
c
e
(

p
a
r
k
e
d
[
"
a
g
e
n
t
"
]
,

p
a
r
k
e
d
[
"
m
e
s
s
a
g
e
s
"
]
,

c
o
r
r
e
c
t
i
o
n
,

_
c
l
o
n
e
_
f
o
r
_
p
e
e
r
(
s
e
l
f
.
d
e
p
s
)
,

p
a
r
k
e
d
.
g
e
t
(
"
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
"
)
,

)

i
f

e
r
r
o
r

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

d
e
l

s
e
l
f
.
_
p
a
r
k
e
d
_
p
e
e
r
s
[
t
a
s
k
_
i
d
]

d
e
l
i
v
e
r
e
d
[
t
a
s
k
_
i
d
]

=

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
(

f
"
s
u
b
a
g
e
n
t

f
a
i
l
e
d

t
o

r
e
s
u
m
e

i
t
s

w
o
r
k
:

{
e
r
r
o
r
}
"

)

_
s
e
t
t
l
e
_
p
e
e
r
_
h
a
n
d
l
e
(
p
a
r
k
e
d
[
"
h
a
n
d
l
e
"
]
)

c
o
n
t
i
n
u
e

o
u
t
p
u
t

=

g
e
t
a
t
t
r
(
r
e
s
u
l
t
,

"
o
u
t
p
u
t
"
,

N
o
n
e
)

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
.
m
e
s
s
a
g
e
s

i
m
p
o
r
t

D
e
f
e
r
r
e
d
T
o
o
l
R
e
q
u
e
s
t
s

i
f

i
s
i
n
s
t
a
n
c
e
(
o
u
t
p
u
t
,

D
e
f
e
r
r
e
d
T
o
o
l
R
e
q
u
e
s
t
s
)

a
n
d

(

o
u
t
p
u
t
.
a
p
p
r
o
v
a
l
s

o
r

o
u
t
p
u
t
.
c
a
l
l
s

)
:

_
r
e
p
a
r
k
_
p
e
e
r
(
p
a
r
k
e
d
,

o
u
t
p
u
t
,

r
e
s
u
l
t
)

c
o
n
t
i
n
u
e

d
e
l

s
e
l
f
.
_
p
a
r
k
e
d
_
p
e
e
r
s
[
t
a
s
k
_
i
d
]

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
.
t
o
o
l
s

i
m
p
o
r
t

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

d
e
l
i
v
e
r
e
d
[
t
a
s
k
_
i
d
]

=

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
(
_
p
e
e
r
_
o
u
t
p
u
t
_
t
e
x
t
(
o
u
t
p
u
t
)
)

_
s
e
t
t
l
e
_
p
e
e
r
_
h
a
n
d
l
e
(
p
a
r
k
e
d
[
"
h
a
n
d
l
e
"
]
)

i
f

n
o
t

s
e
l
f
.
_
p
a
r
k
e
d
_
p
e
e
r
s
:

b
r
e
a
k

#

S
o
m
e
t
h
i
n
g

i
s

s
t
i
l
l

p
a
r
k
e
d

o
n

a

p
e
e
r
:

s
h
o
w

i
t
s

c
u
r
r
e
n
t

c
a
l
l
s

#

a
n
d

w
a
i
t

f
o
r

t
h
e

n
e
x
t

a
n
s
w
e
r
s
.

s
e
l
f
.
p
e
n
d
i
n
g

=

_
p
a
r
k
_
p
e
n
d
i
n
g
(
s
e
l
f
)

s
e
l
f
.
s
t
a
t
e

=

"
w
a
i
t
i
n
g
"

s
e
l
f
.
d
e
t
a
i
l

=

"
w
a
i
t
i
n
g

o
n

a
p
p
r
o
v
a
l
"

s
e
l
f
.
r
e
s
u
m
e
d
.
c
l
e
a
r
(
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
r
e
s
u
m
e
d
.
w
a
i
t
(
)

r
e
t
u
r
n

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
y
n
c

d
e
f

_
r
e
f
r
e
s
h
_
r
e
c
o
r
d
e
d
_
m
o
d
e
l
(
s
e
l
f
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
C
a
r
r
y

t
h
i
s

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
e
d

m
o
d
e
l

o
n
t
o

t
h
e

r
u
n
'
s

d
e
p
s
.

T
h
e

r
e
c
o
r
d

i
s

t
h
e

c
h
o
i
c
e
;

t
h
e

d
e
p
s

a
r
e

w
h
a
t

t
h
e

a
g
e
n
t
'
s

`
`
S
e
l
e
c
t
M
o
d
e
l
`
`

a
n
s
w
e
r
s

f
r
o
m
.

R
e
a
d
i
n
g

i
t

e
a
c
h

p
a
s
s

i
s

w
h
a
t

l
e
t
s

a

p
i
c
k

m
a
d
e

w
h
i
l
e

t
h
e

r
u
n

i
s

p
a
r
k
e
d

-

o
r

w
h
i
l
e

i
t

w
o
r
k
s

-

a
p
p
l
y

t
o

t
h
e

n
e
x
t

r
e
q
u
e
s
t

i
n
s
t
e
a
d

o
f

t
h
e

b
u
i
l
d
-
t
i
m
e

o
n
e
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

a
n

u
n
r
e
a
d
a
b
l
e

r
e
c
o
r
d

l
e
a
v
e
s

t
h
e

r
u
n

w
i
t
h

t
h
e

m
o
d
e
l

i
t

a
l
r
e
a
d
y

h
a
d
,

b
e
c
a
u
s
e

a

t
u
r
n

m
u
s
t

n
o
t

d
i
e

o
v
e
r

a

r
e
a
d
.

"
"
"

i
f

s
e
l
f
.
d
e
p
s

i
s

N
o
n
e
:

r
e
t
u
r
n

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
_
s
t
o
r
e

s
t
o
r
e

=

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
_
s
t
o
r
e
.
g
e
t
_
s
t
o
r
e
(
s
e
l
f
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

v
i
e
w

=

a
w
a
i
t

s
t
o
r
e
.
g
e
t
(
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
_
i
d
=
s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
)

s
e
l
f
.
d
e
p
s
.
c
h
a
t
_
m
o
d
e
l

=

g
e
t
a
t
t
r
(
v
i
e
w
.
s
u
m
m
a
r
y
,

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

o
r

"
"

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

r
e
a
d

b
l
i
p

k
e
e
p
s

t
h
e

c
u
r
r
e
n
t

m
o
d
e
l

r
e
t
u
r
n

#

-
-

t
h
e

r
u
n
'
s

a
c
t
s

-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-

d
e
f

a
n
s
w
e
r
(
s
e
l
f
,

c
a
l
l
s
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
)

-
>

b
o
o
l
:

"
"
"
T
a
k
e

t
h
e

u
s
e
r
'
s

a
n
s
w
e
r
s

f
o
r

t
h
e

p
a
r
k
e
d

c
a
l
l
s
.

:
p
a
r
a
m

c
a
l
l
s
:

`
`
{
t
o
o
l
_
c
a
l
l
_
i
d
:

{
"
a
p
p
r
o
v
e
d
"
,

"
r
e
a
s
o
n
"
,

"
k
i
n
d
"
,

"
r
e
s
u
l
t
"
}
}
`
`

—

a

d
e
c
i
s
i
o
n

f
o
r

a
n

a
p
p
r
o
v
a
l
,

a

r
e
n
d
e
r
e
d

r
e
s
u
l
t

f
o
r

a

q
u
e
s
t
i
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

W
h
e
t
h
e
r

t
h
i
s

r
u
n

i
s

p
a
r
k
e
d

a
n
d

t
o
o
k

t
h
e
m
.

"
"
"

i
f

s
e
l
f
.
s
t
a
t
e

!
=

"
w
a
i
t
i
n
g
"

o
r

n
o
t

s
e
l
f
.
p
e
n
d
i
n
g
:

r
e
t
u
r
n

F
a
l
s
e

#

A

c
a
r
d

r
e
n
d
e
r
e
d

f
r
o
m

t
h
e

p
a
r
e
n
t
'
s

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

p
a
r
t

a
n
s
w
e
r
s

b
y

t
h
e

#

p
a
r
e
n
t
'
s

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

i
d
,

w
h
i
l
e

t
h
e

p
a
r
k
e
d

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
s

a
r
e

w
h
a
t

#

i
s

p
e
n
d
i
n
g
;

t
h
a
t

a
n
s
w
e
r

e
x
p
a
n
d
s

o
n
t
o

t
h
e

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
s
.

#

#

T
h
e

U
I

m
a
y

s
e
n
d

a
n
s
w
e
r
s

k
e
y
e
d

b
y

e
i
t
h
e
r
:

#

-

t
h
e

p
a
r
e
n
t
'
s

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

c
a
l
l

I
D

(
f
r
o
m

p
a
r
e
n
t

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

v
i
e
w
)

#

-

t
h
e

p
e
e
r
'
s

o
w
n

c
a
l
l

I
D

(
f
r
o
m

p
e
e
r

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

v
i
e
w
)

#

B
o
t
h

m
u
s
t

b
e

h
a
n
d
l
e
d

s
o

t
h
e

p
e
e
r
'
s

p
e
n
d
i
n
g

c
a
l
l
s

g
e
t

t
h
e

a
n
s
w
e
r
.

e
x
p
a
n
d
e
d

=

d
i
c
t
(
c
a
l
l
s
)

f
o
r

t
a
s
k
_
i
d
,

p
a
r
k
e
d

i
n

s
e
l
f
.
_
p
a
r
k
e
d
_
p
e
e
r
s
.
i
t
e
m
s
(
)
:

#

C
a
s
e

1
:

A
n
s
w
e
r

k
e
y
e
d

b
y

p
a
r
e
n
t
'
s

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

c
a
l
l

I
D

i
f

t
a
s
k
_
i
d

i
n

e
x
p
a
n
d
e
d
:

i
f

a
n
y
(
c
i
d

i
n

e
x
p
a
n
d
e
d

f
o
r

c
i
d

i
n

p
a
r
k
e
d
[
"
p
e
n
d
i
n
g
"
]
)
:

c
o
n
t
i
n
u
e

f
o
r

c
i
d

i
n

p
a
r
k
e
d
[
"
p
e
n
d
i
n
g
"
]
:

e
x
p
a
n
d
e
d
[
c
i
d
]

=

e
x
p
a
n
d
e
d
[
t
a
s
k
_
i
d
]

#

C
a
s
e

2
:

A
n
s
w
e
r

k
e
y
e
d

d
i
r
e
c
t
l
y

b
y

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

I
D
(
s
)

e
l
i
f

a
n
y
(
c
i
d

i
n

e
x
p
a
n
d
e
d

f
o
r

c
i
d

i
n

p
a
r
k
e
d
[
"
p
e
n
d
i
n
g
"
]
)
:

#

A
l
r
e
a
d
y

h
a
v
e

t
h
e

p
e
e
r
'
s

a
n
s
w
e
r

d
i
r
e
c
t
l
y
;

n
o

e
x
p
a
n
s
i
o
n

n
e
e
d
e
d

c
o
n
t
i
n
u
e

#

A

p
a
r
t
i
a
l

b
a
t
c
h

w
a
i
t
s

f
o
r

t
h
e

l
a
s
t

c
a
r
d
:

t
h
e

r
u
n

m
u
s
t

n
o
t

r
e
s
u
m
e

#

w
i
t
h

t
h
e

c
a
l
l
s

s
t
i
l
l

o
n

s
c
r
e
e
n

u
n
a
n
s
w
e
r
e
d
.

i
f

n
o
t

s
e
t
(
s
e
l
f
.
p
e
n
d
i
n
g
)

<
=

s
e
t
(
e
x
p
a
n
d
e
d
)
:

r
e
t
u
r
n

F
a
l
s
e

t
a
k
e
n

=

{

c
a
l
l
_
i
d
:

{
*
*
s
e
l
f
.
p
e
n
d
i
n
g
[
c
a
l
l
_
i
d
]
,

*
*
e
x
p
a
n
d
e
d
[
c
a
l
l
_
i
d
]
}

f
o
r

c
a
l
l
_
i
d

i
n

s
e
l
f
.
p
e
n
d
i
n
g

}

s
e
l
f
.
p
e
n
d
i
n
g

=

{
}

s
e
l
f
.
_
a
n
s
w
e
r
s

=

t
a
k
e
n

#

A

d
e
c
i
s
i
o
n

o
n

a

g
u
a
r
d
-
p
a
u
s
e
d

c
a
l
l

i
s

t
h
e

u
s
e
r

s
t
e
p
p
i
n
g

i
n
,

#

a
p
p
r
o
v
e

o
r

d
e
n
y

a
l
i
k
e
:

t
h
e

u
n
a
t
t
e
n
d
e
d

s
t
r
e
t
c
h

e
n
d
s

h
e
r
e
,

s
o

#

t
h
e

n
e
x
t

c
a
l
l

d
o
e
s

n
o
t

r
e
-
p
a
u
s
e

o
n

t
h
e

s
t
a
l
e

c
o
u
n
t
.

i
f

a
n
y
(

s
t
r
(
d
e
c
i
s
i
o
n
.
g
e
t
(
"
o
r
i
g
i
n
"
)

o
r

"
"
)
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
_
G
U
A
R
D
_
O
R
I
G
I
N
_
P
R
E
F
I
X
)

f
o
r

d
e
c
i
s
i
o
n

i
n

t
a
k
e
n
.
v
a
l
u
e
s
(
)

)
:

s
e
l
f
.
_
r
e
s
e
t
_
g
u
a
r
d
_
p
r
o
g
r
e
s
s
(
)

s
e
l
f
.
r
e
s
u
m
e
d
.
s
e
t
(
)

r
e
t
u
r
n

T
r
u
e

d
e
f

s
t
e
e
r
(
s
e
l
f
,

t
e
x
t
:

s
t
r
)

-
>

b
o
o
l
:

"
"
"
H
a
n
d

a

m
i
d
-
t
u
r
n

m
e
s
s
a
g
e

t
o

t
h
e

m
o
d
e
l
,

o
n

i
t
s

n
e
x
t

s
t
e
p
.

T
w
o

c
h
a
n
n
e
l
s
,

a
n
d

b
o
t
h

m
a
t
t
e
r
.

T
h
e

r
e
l
a
y
'
s

q
u
e
u
e

i
s

t
h
e

o
n
e

t
h
e

m
o
d
e
l

R
E
A
D
S
:

t
h
e

s
t
e
e
r
i
n
g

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

d
r
a
i
n
s

i
t

b
e
f
o
r
e

e
a
c
h

m
o
d
e
l

r
e
q
u
e
s
t
,

s
o

t
h
e

w
o
r
d
s

l
a
n
d

b
e
t
w
e
e
n

s
t
e
p
s

i
n
s
t
e
a
d

o
f

w
a
i
t
i
n
g

f
o
r

a

p
a
s
s

b
o
u
n
d
a
r
y

-

w
h
i
c
h
,

o
n
e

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

p
a
s
s

b
e
i
n
g

t
h
e

e
n
t
i
r
e

a
g
e
n
t

l
o
o
p
,

m
e
a
n
t

a
f
t
e
r

t
h
e

l
a
s
t

o
f

t
h
e

t
u
r
n
'
s

t
o
o
l

c
a
l
l
s
.

T
h
e

r
u
n
'
s

o
w
n

l
i
s
t

i
s

t
h
e

o
n
e

t
h
e

T
R
A
N
S
C
R
I
P
T

s
h
o
w
s
,

d
r
a
i
n
e
d

a
t

t
h
e

n
e
x
t

b
o
u
n
d
a
r
y
,

s
o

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

r
e
c
o
r
d
s

w
h
a
t

w
a
s

s
a
i
d
.

:
p
a
r
a
m

t
e
x
t
:

T
h
e

u
s
e
r
'
s

w
o
r
d
s
.

:
r
e
t
u
r
n
:

W
h
e
t
h
e
r

t
h
i
s

r
u
n

c
a
n

s
t
i
l
l

t
a
k
e

t
h
e
m
.

"
"
"

i
f

s
e
l
f
.
s
t
a
t
e

i
n

{
"
d
o
n
e
"
,

"
f
a
i
l
e
d
"
}
:

r
e
t
u
r
n

F
a
l
s
e

#

T
h
e

u
s
e
r

i
s

h
e
r
e
:

t
h
e

u
n
a
t
t
e
n
d
e
d

s
t
r
e
t
c
h

e
n
d
s

w
i
t
h

t
h
i
s

m
e
s
s
a
g
e
.

s
e
l
f
.
_
r
e
s
e
t
_
g
u
a
r
d
_
p
r
o
g
r
e
s
s
(
)

#

P
a
r
k
e
d

o
n

g
u
a
r
d

p
a
u
s
e
s

a
l
o
n
e
,

t
h
e

m
e
s
s
a
g
e

I
S

t
h
e

d
e
c
i
s
i
o
n

t
h
e

#

g
u
a
r
d

p
a
u
s
e
d

f
o
r

-

r
e
l
e
a
s
i
n
g

i
t

h
e
r
e

k
e
e
p
s

t
h
e

s
t
e
e
r

f
r
o
m

e
v
e
r

#

r
e
s
u
m
i
n
g

t
h
e

p
a
s
s

w
i
t
h
o
u
t

i
t
s

p
a
r
k
e
d

c
a
l
l

d
e
c
i
d
e
d

(
w
h
i
c
h

r
e
a
d
s

#

t
o

t
h
e

m
o
d
e
l

a
s

a

l
o
s
t

o
r

d
e
n
i
e
d

r
e
s
u
l
t
)
.

A

p
a
r
k

m
i
x
i
n
g

r
e
a
l

#

u
s
e
r

d
e
c
i
s
i
o
n
s

s
t
i
l
l

w
a
i
t
s

f
o
r

t
h
o
s
e

a
n
s
w
e
r
s
;

t
h
e

s
t
e
e
r

q
u
e
u
e
s
.

i
f

s
e
l
f
.
s
t
a
t
e

=
=

"
w
a
i
t
i
n
g
"

a
n
d

s
e
l
f
.
p
e
n
d
i
n
g
:

g
u
a
r
d
_
i
d
s

=

[

c
i
d

f
o
r

c
i
d
,

d
e
c
i
s
i
o
n

i
n

s
e
l
f
.
p
e
n
d
i
n
g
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

s
t
r
(
d
e
c
i
s
i
o
n
.
g
e
t
(
"
o
r
i
g
i
n
"
)

o
r

"
"
)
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

_
G
U
A
R
D
_
O
R
I
G
I
N
_
P
R
E
F
I
X

)

]

i
f

g
u
a
r
d
_
i
d
s

a
n
d

s
e
t
(
g
u
a
r
d
_
i
d
s
)

=
=

s
e
t
(
s
e
l
f
.
p
e
n
d
i
n
g
)
:

s
e
l
f
.
a
n
s
w
e
r
(
{

c
i
d
:

{
"
a
p
p
r
o
v
e
d
"
:

T
r
u
e
,

"
k
i
n
d
"
:

"
a
p
p
r
o
v
a
l
"
}

f
o
r

c
i
d

i
n

g
u
a
r
d
_
i
d
s

}
)

#

T
h
e

l
i
b
r
a
r
y
'
s

o
w
n

p
e
n
d
i
n
g
-
m
e
s
s
a
g
e

q
u
e
u
e
:

t
h
e

a
u
t
o
-
i
n
j
e
c
t
e
d

#

P
e
n
d
i
n
g
M
e
s
s
a
g
e
D
r
a
i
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

d
r
a
i
n
s

i
t

i
n
t
o

t
h
e

N
E
X
T

m
o
d
e
l

#

r
e
q
u
e
s
t
,

s
o

t
h
e

m
o
d
e
l

r
e
a
d
s

t
h
e

s
t
e
e
r

b
e
t
w
e
e
n

i
t
s

s
t
e
p
s

r
a
t
h
e
r

#

t
h
a
n

a
t

a

p
a
s
s

b
o
u
n
d
a
r
y

-

w
h
i
c
h
,

o
n
e

p
a
s
s

b
e
i
n
g

t
h
e

w
h
o
l
e

a
g
e
n
t

#

l
o
o
p
,

m
e
a
n
t

a
f
t
e
r

t
h
e

l
a
s
t

o
f

t
h
e

t
u
r
n
'
s

t
o
o
l

c
a
l
l
s
.

r
u
n

=

s
e
l
f
.
_
a
c
t
i
v
e
_
r
u
n

i
f

r
u
n

i
s

n
o
t

N
o
n
e

a
n
d

h
a
s
a
t
t
r
(
r
u
n
,

"
e
n
q
u
e
u
e
"
)
:

t
r
y
:

r
u
n
.
e
n
q
u
e
u
e
(
t
e
x
t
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
s
t
e
e
r

n
o
t

d
e
l
i
v
e
r
e
d

m
i
d
-
t
u
r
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

s
e
l
f
.
_
s
t
e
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
t
e
x
t
)

r
e
t
u
r
n

T
r
u
e

d
e
f

c
a
n
c
e
l
(
s
e
l
f
,

r
e
a
s
o
n
:

s
t
r

=

"
s
t
o
p
p
e
d

b
y

u
s
e
r
"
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
t
o
p

t
h
e

r
u
n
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

e
x
p
l
i
c
i
t

S
t
o
p
.

:
p
a
r
a
m

r
e
a
s
o
n
:

R
e
c
o
r
d
e
d

a
s

t
h
e

o
u
t
c
o
m
e
'
s

d
e
t
a
i
l
.

"
"
"

s
e
l
f
.
c
a
n
c
e
l
l
e
d

=

T
r
u
e

s
e
l
f
.
s
t
a
t
e

=

"
c
a
n
c
e
l
l
e
d
"

s
e
l
f
.
d
e
t
a
i
l

=

r
e
a
s
o
n

s
e
l
f
.
o
u
t
c
o
m
e

=

{
"
k
i
n
d
"
:

"
r
u
n
"
,

"
d
e
t
a
i
l
"
:

r
e
a
s
o
n
,

"
s
u
c
c
e
s
s
"
:

F
a
l
s
e
}

#

T
h
e

p
a
r
k

i
s

o
v
e
r
:

l
e
a
v
i
n
g

t
h
e

c
a
l
l
s

l
i
s
t
e
d

w
o
u
l
d

a
d
v
e
r
t
i
s
e

t
h
e
m

#

a
s

p
e
n
d
i
n
g

i
n

t
h
e

s
e
t
t
l
e
d

s
t
a
t
u
s
,

e
x
a
c
t
l
y

w
h
a
t

a

d
u
r
a
b
l
e

s
t
o
p

#

a
l
r
e
a
d
y

a
v
o
i
d
s

o
n

t
h
e

r
e
c
o
r
d
.

s
e
l
f
.
p
e
n
d
i
n
g

=

{
}

s
e
l
f
.
_
p
a
r
k
e
d
_
r
e
s
t

=

{
}

i
f

s
e
l
f
.
t
a
s
k

i
s

n
o
t

N
o
n
e

a
n
d

n
o
t

s
e
l
f
.
t
a
s
k
.
d
o
n
e
(
)
:

s
e
l
f
.
t
a
s
k
.
c
a
n
c
e
l
(
)

#

A

r
u
n

p
a
r
k
e
d

o
n

a

g
a
t
e

i
s

n
o
t

e
x
e
c
u
t
i
n
g
:

r
e
l
e
a
s
e

t
h
e

w
a
i
t

s
o

t
h
e

#

l
o
o
p

o
b
s
e
r
v
e
s

t
h
e

c
a
n
c
e
l

a
n
d

e
x
i
t
s

i
n
s
t
e
a
d

o
f

h
a
n
g
i
n
g
.

s
e
l
f
.
r
e
s
u
m
e
d
.
s
e
t
(
)

#

-
-

t
h
e

f
e
e
d

-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-

a
s
y
n
c

d
e
f

s
u
b
s
c
r
i
b
e
(
s
e
l
f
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
T
h
e

t
u
r
n
'
s

w
i
r
e

f
r
a
m
e
s
:

e
n
c
o
d
e
d
,

s
o

a

r
e
a
d
e
r

g
e
t
s

S
S
E

e
i
t
h
e
r

w
a
y
.

O
n
e

r
u
n
,

o
n
e

f
e
e
d
.

A

s
e
c
o
n
d

r
e
a
d
e
r

—

t
h
e

a
n
s
w
e
r

P
O
S
T

t
h
a
t

r
e
s
u
m
e
s

t
h
e

r
u
n
,

a

r
e
c
o
n
n
e
c
t
,

a

s
e
c
o
n
d

t
a
b

—

g
e
t
s

a
n

e
m
p
t
y

s
t
r
e
a
m
:

t
h
e

e
v
e
n
t
s

a
l
r
e
a
d
y

b
e
l
o
n
g

t
o

t
h
e

r
e
a
d
e
r

h
o
l
d
i
n
g

t
h
e

t
u
r
n
,

a
n
d

t
w
o

f
e
e
d
s

o
f

t
h
e

s
a
m
e

e
v
e
n
t
s

c
o
l
l
i
d
e

o
n

t
h
e

w
i
r
e
,

w
h
i
c
h

t
h
e

c
l
i
e
n
t
'
s

m
e
s
s
a
g
e

b
u
i
l
d
e
r

r
e
j
e
c
t
s
.

:
r
e
t
u
r
n
:

A
s
y
n
c

i
t
e
r
a
t
o
r

o
f

`
`
d
a
t
a
:

{
.
.
.
}
`
`

f
r
a
m
e
s
,

o
r

n
o
t
h
i
n
g

w
h
e
n

a
n
o
t
h
e
r

r
e
a
d
e
r

a
l
r
e
a
d
y

o
w
n
s

t
h
i
s

r
u
n
'
s

f
e
e
d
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

e
n
c
o
d
e
_
r
u
n
_
s
t
r
e
a
m

i
f

n
o
t

s
e
l
f
.
_
c
l
a
i
m
_
f
e
e
d
(
)
:

r
e
t
u
r
n

t
r
y
:

a
s
y
n
c

f
o
r

f
r
a
m
e

i
n

e
n
c
o
d
e
_
r
u
n
_
s
t
r
e
a
m
(
s
e
l
f
.
e
v
e
n
t
s
_
s
t
r
e
a
m
(
)
)
:

y
i
e
l
d

f
r
a
m
e

f
i
n
a
l
l
y
:

s
e
l
f
.
_
r
e
l
e
a
s
e
_
f
e
e
d
(
)

d
e
f

_
c
l
a
i
m
_
f
e
e
d
(
s
e
l
f
)

-
>

b
o
o
l
:

"
"
"
T
a
k
e

t
h
e

r
u
n
'
s

f
e
e
d
,

o
r

r
e
p
o
r
t

t
h
a
t

a

r
e
a
d
e
r

a
l
r
e
a
d
y

h
o
l
d
s

i
t
.
"
"
"

i
f

s
e
l
f
.
_
f
e
e
d
_
o
w
n
e
r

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
t
u
r
n

F
a
l
s
e

s
e
l
f
.
_
f
e
e
d
_
o
w
n
e
r

=

T
r
u
e

r
e
t
u
r
n

T
r
u
e

d
e
f

_
r
e
l
e
a
s
e
_
f
e
e
d
(
s
e
l
f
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
H
a
n
d

t
h
e

f
e
e
d

b
a
c
k
,

w
h
e
n

t
h
e

h
o
l
d
i
n
g

r
e
a
d
e
r

g
o
e
s

a
w
a
y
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
f
e
e
d
_
o
w
n
e
r

=

N
o
n
e

a
s
y
n
c

d
e
f

e
v
e
n
t
s
_
s
t
r
e
a
m
(
s
e
l
f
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
T
h
e

t
u
r
n
'
s

l
i
v
e

e
v
e
n
t
s
,

j
o
i
n
e
d

w
h
e
r
e

t
h
e

r
u
n

i
s

n
o
w
.

A

r
e
c
o
n
n
e
c
t
i
n
g

r
e
a
d
e
r

j
o
i
n
s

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
p
l
a
y
s
:

t
h
e

e
n
c
o
d
e
r

c
o
n
s
u
m
e
s

t
h
e

e
v
e
n
t

o
b
j
e
c
t
s

a
s

i
t

w
r
i
t
e
s

t
h
e
m
,

s
o

a

s
e
c
o
n
d

p
a
s
s

o
v
e
r

t
h
e

s
a
m
e

o
b
j
e
c
t
s

e
m
i
t
s

e
n
d
s

w
i
t
h
o
u
t

s
t
a
r
t
s

a
n
d

t
h
e

r
e
a
d
e
r
'
s

m
e
s
s
a
g
e

b
u
i
l
d
e
r

r
e
j
e
c
t
s

t
h
e

s
t
r
e
a
m
.

T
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

h
o
l
d
s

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

c
o
p
y

o
f

t
h
i
s

t
u
r
n
,

a
n
d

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
s

A
P
I

r
e
p
l
a
y
s

a

f
i
n
i
s
h
e
d

t
u
r
n

f
r
o
m

t
h
e
r
e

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

a

d
u
r
a
b
l
e

r
e
c
o
r
d

i
s

f
o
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

A
s
y
n
c

i
t
e
r
a
t
o
r

o
f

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

n
a
t
i
v
e

e
v
e
n
t
s
,

f
r
o
m

n
o
w

o
n
.

"
"
"

t
r
y
:

w
h
i
l
e

T
r
u
e
:

i
f

s
e
l
f
.
_
d
o
n
e
.
i
s
_
s
e
t
(
)

a
n
d

s
e
l
f
.
_
q
u
e
u
e
.
e
m
p
t
y
(
)
:

r
e
t
u
r
n

i
f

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
r
e
q
u
e
s
t
e
d
(
)
:

r
e
t
u
r
n

t
r
y
:

e
v
e
n
t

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
w
a
i
t
_
f
o
r
(

s
e
l
f
.
_
q
u
e
u
e
.
g
e
t
(
)
,

t
i
m
e
o
u
t
=
0
.
2
5

)

e
x
c
e
p
t

T
i
m
e
o
u
t
E
r
r
o
r
:

c
o
n
t
i
n
u
e

s
e
l
f
.
e
v
e
n
t
s
.
a
p
p
e
n
d
(
e
v
e
n
t
)

y
i
e
l
d

e
v
e
n
t

e
x
c
e
p
t

a
s
y
n
c
i
o
.
C
a
n
c
e
l
l
e
d
E
r
r
o
r
:

#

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

#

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

—

b
e
f
o
r
e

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

#

a
b
o
v
e
.

E
n
d
i
n
g

h
e
r
e

i
s

c
o
r
r
e
c
t
:

t
h
e

r
e
a
d
e
r

r
e
j
o
i
n
s

f
r
o
m

#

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

r
e
c
o
r
d
,

a
n
d

a

c
a
n
c
e
l
l
e
d

g
e
n
e
r
a
t
o
r

t
h
a
t

#

p
r
o
p
a
g
a
t
e
s

l
o
g
s

a
s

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

o
n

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

r
e
t
u
r
n

d
e
f

p
u
s
h
(
s
e
l
f
,

e
v
e
n
t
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
c
o
r
d

o
n
e

n
a
t
i
v
e

e
v
e
n
t

o
f

t
h
e

l
i
v
e

r
u
n
.

:
p
a
r
a
m

e
v
e
n
t
:

T
h
e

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

n
a
t
i
v
e

e
v
e
n
t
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
q
u
e
u
e
.
p
u
t
_
n
o
w
a
i
t
(
e
v
e
n
t
)

#

-
-

s
t
a
t
u
s

-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-
-

a
s
y
n
c

d
e
f

s
t
a
t
u
s
(
s
e
l
f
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

A
n
y
]
:

"
"
"
W
h
a
t

t
h
e

r
u
n

i
s

d
o
i
n
g
,

i
n

t
h
e

s
h
a
p
e

t
h
e

r
o
u
t
e
s

a
n
s
w
e
r

w
i
t
h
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
l
i
v
e
"
:

s
e
l
f
.
s
t
a
t
e

i
n

{
"
r
u
n
n
i
n
g
"
,

"
w
a
i
t
i
n
g
"
}
,

"
s
t
a
t
e
"
:

s
e
l
f
.
s
t
a
t
e
,

"
d
e
t
a
i
l
"
:

s
e
l
f
.
d
e
t
a
i
l
,

"
o
u
t
c
o
m
e
"
:

s
e
l
f
.
o
u
t
c
o
m
e
,

"
p
e
n
d
i
n
g
"
:

[

{
"
t
o
o
l
_
c
a
l
l
_
i
d
"
:

c
a
l
l
_
i
d
,

*
*
d
e
c
i
s
i
o
n
}

f
o
r

c
a
l
l
_
i
d
,

d
e
c
i
s
i
o
n

i
n

s
e
l
f
.
p
e
n
d
i
n
g
.
i
t
e
m
s
(
)

]
,

}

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
t
t
l
e
(
s
e
l
f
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
l
e
a
s
e

a

f
i
n
i
s
h
e
d

r
u
n

f
r
o
m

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
,

k
e
e
p
i
n
g

i
t
s

o
u
t
c
o
m
e
.

A

r
u
n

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

w
h
i
l
e

s
o
m
e
t
h
i
n
g

c
a
n

s
t
i
l
l

b
e

s
e
n
t

t
o

i
t
:

a

p
u
s
h
,

a

s
t
e
e
r
,

a
n

a
p
p
r
o
v
a
l
,

a

r
e
s
u
m
e
.

O
n
c
e

i
t

i
s

o
v
e
r

t
h
e
r
e

i
s

n
o
n
e

o
f

t
h
a
t

l
e
f
t
,

a
n
d

w
h
a
t

i
t

h
o
l
d
s

-

t
h
e

w
h
o
l
e

e
v
e
n
t

j
o
u
r
n
a
l

o
f

e
v
e
r
y

p
a
s
s

-

i
s

m
e
m
o
r
y

n
o
t
h
i
n
g

r
e
a
d
s

a
g
a
i
n
:

a

r
e
l
o
a
d

r
e
b
u
i
l
d
s

t
h
e

t
u
r
n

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

r
e
c
o
r
d
,

a
n
d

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

k
e
e
p
s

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

c
o
p
y

o
f

t
h
e

r
u
n
.

W
h
a
t

m
u
s
t

s
u
r
v
i
v
e

t
h
e

r
e
l
e
a
s
e

i
s

t
h
e

O
U
T
C
O
M
E
,

b
e
c
a
u
s
e

i
t

i
s

w
h
a
t

t
h
e

c
l
i
e
n
t
'
s

p
o
l
l

a
f
t
e
r

t
h
e

s
t
r
e
a
m

c
l
o
s
e
d

r
e
a
d
s
:

w
h
e
t
h
e
r

t
h
e

t
u
r
n

f
a
i
l
e
d
,

a
n
d

w
h
y
.

S
o

t
h
e

s
t
a
t
u
s

i
s

s
t
o
r
e
d
,

b
o
u
n
d
e
d
,

o
l
d
e
s
t

f
i
r
s
t
.

A

p
a
r
k
e
d

r
u
n

i
s

n
o
t

t
e
r
m
i
n
a
l

a
n
d

i
s

l
e
f
t

a
l
o
n
e
:

i
t

i
s

w
a
i
t
i
n
g

f
o
r

a

d
e
c
i
s
i
o
n
,

n
o
t

f
i
n
i
s
h
e
d
.

"
"
"

i
f

s
e
l
f
.
s
t
a
t
e

n
o
t

i
n

_
T
E
R
M
I
N
A
L
_
S
T
A
T
E
S
:

r
e
t
u
r
n

p
a
y
l
o
a
d

=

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
s
t
a
t
u
s
(
)

p
a
y
l
o
a
d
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
"
g
e
n
e
r
a
t
i
o
n
"
,

0
)

p
a
y
l
o
a
d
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
"
s
t
e
e
r
i
n
g
"
,

[
]
)

_
r
u
n
s
.
p
o
p
(
s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
,

N
o
n
e
)

_
p
u
b
l
i
s
h
_
l
i
v
e
_
s
e
t
(
)

_
o
u
t
c
o
m
e
s
.
p
o
p
(
s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
,

N
o
n
e
)

_
o
u
t
c
o
m
e
s
[
s
e
l
f
.
s
e
s
s
i
o
n
_
i
d
]

=

p
a
y
l
o
a
d

w
h
i
l
e

l
e
n
(
_
o
u
t
c
o
m
e
s
)

>

_
O
U
T
C
O
M
E
_
H
I
S
T
O
R
Y
:

_
o
u
t
c
o
m
e
s
.
p
o
p
i
t
e
m
(
l
a
s
t
=
F
a
l
s
e
)

d
e
f

_
f
a
b
r
i
c
a
t
e
d
_
t
o
o
l
_
r
e
s
u
l
t
s
(
r
e
s
u
l
t
:

A
n
y
)

-
>

l
i
s
t
[
s
t
r
]
:

"
"
"
T
h
e

t
o
o
l
-
r
e
s
u
l
t

t
e
x
t

a

p
a
s
s

w
r
o
t
e

f
o
r

c
a
l
l
s

i
t

n
e
v
e
r

m
a
d
e
.

A

r
e
a
l

t
o
o
l

r
e
s
u
l
t

a
l
w
a
y
s

t
r
a
v
e
l
s

w
i
t
h

t
h
e

c
a
l
l

t
h
a
t

p
r
o
d
u
c
e
d

i
t
:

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

c
a
r
r
i
e
s

t
h
e

`
`
T
o
o
l
C
a
l
l
P
a
r
t
`
`
,

a
n
d

t
h
e

r
e
q
u
e
s
t

a
f
t
e
r

i
t

c
a
r
r
i
e
s

t
h
e

r
e
t
u
r
n
.

A

r
e
s
p
o
n
s
e

c
a
r
r
y
i
n
g

r
e
s
u
l
t

t
e
x
t

w
i
t
h

N
O

c
a
l
l

o
f

i
t
s

o
w
n

i
s

n
o
t

a

t
u
r
n

t
h
a
t

u
s
e
d

i
t
s

t
o
o
l
s

-

i
t

i
s

a

m
o
d
e
l

n
a
r
r
a
t
i
n
g

w
o
r
k

i
t

d
i
d

n
o
t

d
o
,

a
n
d

e
v
e
r
y
t
h
i
n
g

i
t

"
g
o
t

b
a
c
k
"

i
s

i
n
v
e
n
t
e
d
.

T
h
a
t

i
s

w
h
a
t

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
d

t
u
r
n

d
i
d
:

i
t

d
e
s
c
r
i
b
e
d

r
e
a
d
i
n
g

a

d
i
r
e
c
t
o
r
y

t
h
a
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
,

a
f
t
e
r

t
h
e

t
o
o
l

h
a
d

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
N
o
t

a

d
i
r
e
c
t
o
r
y
`
`
,

a
n
d

q
u
o
t
e
d

a

s
h
a
2
5
6

f
o
r

a

w
r
i
t
e

t
h
a
t

n
e
v
e
r

h
a
p
p
e
n
e
d
.

O
n
l
y

t
h
e

N
E
W

m
e
s
s
a
g
e
s

o
f

t
h
e

p
a
s
s

a
r
e

e
x
a
m
i
n
e
d
:

h
i
s
t
o
r
y

t
h
e

c
l
i
e
n
t

r
e
s
e
n
t

h
o
l
d
s

t
h
e

r
e
t
u
r
n
s

o
f

t
u
r
n
s

t
h
a
t

r
e
a
l
l
y

r
a
n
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
u
l
t
:

T
h
e

p
a
s
s
'
s

r
e
s
u
l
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

i
n
v
e
n
t
e
d

r
e
s
u
l
t

t
e
x
t
,

q
u
o
t
e
d

b
a
c
k

s
o

t
h
e

m
o
d
e
l

i
s

t
o
l
d

w
h
a
t

i
t

d
i
d
.

"
"
"

m
a
r
k
e
r

=

"
<
f
u
n
c
t
i
o
n
_
r
e
s
u
l
t
s
>
"

m
e
s
s
a
g
e
s
:

l
i
s
t
[
A
n
y
]

=

[
]

f
o
r

a
t
t
r
i
b
u
t
e

i
n

(
"
n
e
w
_
m
e
s
s
a
g
e
s
"
,

"
a
l
l
_
m
e
s
s
a
g
e
s
"
)
:

g
e
t
t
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
r
e
s
u
l
t
,

a
t
t
r
i
b
u
t
e
,

N
o
n
e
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
g
e
t
t
e
r
)
:

t
r
y
:

m
e
s
s
a
g
e
s

=

l
i
s
t
(
g
e
t
t
e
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

g
u
a
r
d
e
d

m
e
s
s
a
g
e
s

=

[
]

b
r
e
a
k

i
n
v
e
n
t
e
d
:

l
i
s
t
[
s
t
r
]

=

[
]

f
o
r

m
e
s
s
a
g
e

i
n

m
e
s
s
a
g
e
s
:

p
a
r
t
s

=

l
i
s
t
(
g
e
t
a
t
t
r
(
m
e
s
s
a
g
e
,

"
p
a
r
t
s
"
,

N
o
n
e
)

o
r

[
]
)

i
f

a
n
y
(
t
y
p
e
(
p
a
r
t
)
.
_
_
n
a
m
e
_
_

=
=

"
T
o
o
l
C
a
l
l
P
a
r
t
"

f
o
r

p
a
r
t

i
n

p
a
r
t
s
)
:

c
o
n
t
i
n
u
e

f
o
r

p
a
r
t

i
n

p
a
r
t
s
:

i
f

_
i
s
_
t
o
o
l
_
r
e
s
u
l
t
_
t
e
x
t
(
p
a
r
t
,

m
a
r
k
e
r
)
:

i
n
v
e
n
t
e
d
.
a
p
p
e
n
d
(
s
t
r
(
g
e
t
a
t
t
r
(
p
a
r
t
,

"
c
o
n
t
e
n
t
"
,

"
"
)

o
r

"
"
)
)

r
e
t
u
r
n

i
n
v
e
n
t
e
d

d
e
f

_
f
a
b
r
i
c
a
t
i
o
n
_
f
e
e
d
b
a
c
k
(
i
n
v
e
n
t
e
d
:

l
i
s
t
[
s
t
r
]
)

-
>

s
t
r
:

"
"
"
W
h
a
t

t
h
e

m
o
d
e
l

i
s

t
o
l
d

w
h
e
n

i
t

n
a
r
r
a
t
e
s

t
o
o
l

r
e
s
u
l
t
s

i
t

n
e
v
e
r

g
o
t
.

T
h
e

c
o
r
r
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
s

t
h
e

f
a
i
l
u
r
e
,

q
u
o
t
e
s

a

s
l
i
c
e

o
f

t
h
e

i
n
v
e
n
t
e
d

t
e
x
t

s
o

t
h
e

m
o
d
e
l

c
a
n

s
e
e

i
t
s

o
w
n

w
o
r
d
s
,

a
n
d

s
t
a
t
e
s

t
h
e

r
u
l
e
:

a

r
e
s
u
l
t

m
a
y

o
n
l
y

b
e

d
e
s
c
r
i
b
e
d

o
n
c
e

t
h
e

t
o
o
l

t
h
a
t

p
r
o
d
u
c
e
d

i
t

h
a
s

b
e
e
n

c
a
l
l
e
d
.

:
p
a
r
a
m

i
n
v
e
n
t
e
d
:

T
h
e

t
o
o
l
-
r
e
s
u
l
t

t
e
x
t

t
h
e

p
a
s
s

w
r
o
t
e

w
i
t
h

n
o

c
a
l
l
s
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

p
r
o
m
p
t

t
o

s
e
n
d

b
a
c
k

a
s

t
h
e

n
e
x
t

p
a
s
s
.

"
"
"

s
a
m
p
l
e

=

(
i
n
v
e
n
t
e
d
[
0
]

i
f

i
n
v
e
n
t
e
d

e
l
s
e

"
"
)
.
s
t
r
i
p
(
)

i
f

l
e
n
(
s
a
m
p
l
e
)

>

_
F
A
B
R
I
C
A
T
I
O
N
_
Q
U
O
T
E
_
C
H
A
R
S
:

s
a
m
p
l
e

=

f
"
{
s
a
m
p
l
e
[
:
_
F
A
B
R
I
C
A
T
I
O
N
_
Q
U
O
T
E
_
C
H
A
R
S
]
}
.
.
.
"

r
e
t
u
r
n

(

"
Y
o
u
r

a
n
s
w
e
r

i
s

n
o
t

a
c
c
e
p
t
a
b
l
e

a
n
d

w
a
s

n
o
t

u
s
e
d
.

I
t

r
e
p
o
r
t
s

t
o
o
l

"

"
r
e
s
u
l
t
s

f
o
r

t
o
o
l

c
a
l
l
s

y
o
u

n
e
v
e
r

m
a
d
e
:
\
n
\
n
"

f
"
{
s
a
m
p
l
e

o
r

'
(
t
o
o
l
-
r
e
s
u
l
t

t
e
x
t

w
i
t
h

n
o

c
o
r
r
e
s
p
o
n
d
i
n
g

t
o
o
l

c
a
l
l
)
'
}
\
n
\
n
"

"
Y
o
u

d
i
d

n
o
t

c
a
l
l

a
n
y

t
o
o
l
.

T
h
o
s
e

r
e
s
u
l
t
s

a
r
e

i
n
v
e
n
t
e
d
,

a
n
d

a
n
y

"

"
f
i
l
e
,

d
i
r
e
c
t
o
r
y

o
r

h
a
s
h

y
o
u

n
a
m
e
d

m
a
y

n
o
t

e
x
i
s
t
.

D
o

n
o
t

d
e
s
c
r
i
b
e

"

"
w
h
a
t

a

t
o
o
l

r
e
t
u
r
n
e
d

u
n
l
e
s
s

y
o
u

a
c
t
u
a
l
l
y

c
a
l
l
e
d

i
t

i
n

t
h
i
s

t
u
r
n
.

"

"
C
a
l
l

t
h
e

t
o
o
l
s

y
o
u

n
e
e
d

-

r
e
a
d
_
f
i
l
e
,

l
s
,

g
r
e
p
,

"

"
w
r
i
t
e
_
f
i
l
e

-

a
n
d

a
n
s
w
e
r

o
n
l
y

f
r
o
m

w
h
a
t

t
h
e
y

r
e
a
l
l
y

r
e
t
u
r
n
.

I
f

a

"

"
t
o
o
l

r
e
p
o
r
t
s

t
h
a
t

a

p
a
t
h

i
s

n
o
t

a

d
i
r
e
c
t
o
r
y

o
r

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
,

"

"
t
h
a
t

i
s

t
h
e

a
n
s
w
e
r
:

s
a
y

s
o
,

d
o

n
o
t

f
i
l
l

t
h
e

g
a
p
.
"

)

d
e
f

_
s
t
a
r
t
s
_
w
i
t
h
(
s
e
q
:

l
i
s
t
[
A
n
y
]
,

p
r
e
f
i
x
:

l
i
s
t
[
A
n
y
]
)

-
>

b
o
o
l
:

"
"
"
T
r
u
e

w
h
e
n

`
`
s
e
q
`
`

o
p
e
n
s

w
i
t
h

`
`
p
r
e
f
i
x
`
`
,

o
b
j
e
c
t
-
i
d
e
n
t
i
t
y

f
i
r
s
t
.

U
s
e
d

t
o

t
e
l
l

a

r
u
n
'
s

u
n
t
o
u
c
h
e
d

m
e
s
s
a
g
e

v
i
e
w

a
p
a
r
t

f
r
o
m

o
n
e

a

c
o
m
p
a
c
t
i
o
n

r
e
w
r
o
t
e
.

I
d
e
n
t
i
t
y

c
o
v
e
r
s

t
h
e

c
o
m
m
o
n

c
a
s
e

(
t
h
e

s
a
m
e

m
e
s
s
a
g
e

o
b
j
e
c
t
s

f
l
o
w

t
h
r
o
u
g
h
)
,

e
q
u
a
l
i
t
y

c
o
v
e
r
s

r
e
b
u
i
l
t
-
b
u
t
-
e
q
u
a
l

m
e
s
s
a
g
e
s
;

a
n
y
t
h
i
n
g

e
l
s
e

m
e
a
n
s

t
h
e

v
i
e
w

w
a
s

r
e
w
r
i
t
t
e
n

a
n
d

t
h
e

p
r
e
f
i
x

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

t
o

b
u
i
l
d

o
n
.

"
"
"

i
f

n
o
t

p
r
e
f
i
x
:

r
e
t
u
r
n

T
r
u
e

i
f

l
e
n
(
s
e
q
)

<

l
e
n
(
p
r
e
f
i
x
)
:

r
e
t
u
r
n

F
a
l
s
e

t
r
y
:

r
e
t
u
r
n

a
l
l
(
a

i
s

b

o
r

a

=
=

b

f
o
r

a
,

b

i
n

z
i
p
(
s
e
q
[
:

l
e
n
(
p
r
e
f
i
x
)
]
,

p
r
e
f
i
x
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

u
n
c
o
m
p
a
r
a
b
l
e

m
e
s
s
a
g
e
s

m
e
a
n

"
r
e
w
r
i
t
t
e
n
"

r
e
t
u
r
n

F
a
l
s
e

d
e
f

_
f
a
i
l
e
d
_
t
u
r
n
_
n
o
t
e
(
d
e
t
a
i
l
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
T
h
e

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
l
o
s
e
s

a

t
u
r
n

w
h
i
c
h

f
a
i
l
e
d
:

w
h
y

i
t

h
a
s

n
o

a
n
s
w
e
r
.

O
n
e

i
m
p
l
e
m
e
n
t
a
t
i
o
n
,

b
e
c
a
u
s
e

a

f
a
i
l
e
d

t
u
r
n

i
s

s
t
o
r
e
d

f
r
o
m

m
o
r
e

t
h
a
n

o
n
e

p
l
a
c
e

a
n
d

t
w
o

c
o
p
i
e
s

o
f

t
h
i
s

t
e
x
t

w
o
u
l
d

d
r
i
f
t

a
p
a
r
t

-

t
h
e

n
o
t
e

i
s

w
h
a
t

t
h
e

u
s
e
r

r
e
a
d
s
,

a
n
d

w
h
a
t

a

l
a
t
e
r

r
e
a
d
e
r

o
f

t
h
e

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

r
e
a
s
o
n
s

f
r
o
m
.

I
t

i
s

b
e
r
g
'
s

s
t
a
t
e
m
e
n
t

A
B
O
U
T

t
h
e

t
u
r
n
,

w
r
i
t
t
e
n

i
n

t
h
e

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
'
s

v
o
i
c
e

a
s

a

s
y
s
t
e
m

p
r
o
m
p
t

p
a
r
t
,

n
o
t

a
n

a
n
s
w
e
r

t
h
e

m
o
d
e
l

g
a
v
e
:

a

`
`
M
o
d
e
l
R
e
s
p
o
n
s
e
`
`

r
e
a
d
s

o
n

t
h
e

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

a
s

t
h
e

a
g
e
n
t

h
a
v
i
n
g

e
x
p
l
a
i
n
e
d

i
t
s

o
w
n

f
a
i
l
u
r
e
,

w
h
i
c
h

i
s

b
o
t
h

f
a
l
s
e

a
n
d

h
a
r
d
e
r

t
o

t
e
l
l

a
p
a
r
t

f
r
o
m

w
h
a
t

t
h
e

m
o
d
e
l

a
c
t
u
a
l
l
y

s
a
i
d
.

A

s
y
s
t
e
m

p
a
r
t

i
s

w
h
a
t

t
h
e

U
I

a
l
r
e
a
d
y

r
e
n
d
e
r
s

a
s

a

S
y
s
t
e
m

b
u
b
b
l
e
,

s
o

i
t

r
e
a
d
s

a
s

w
h
a
t

i
t

i
s

a
n
d

b
o
t
h

t
h
e

u
s
e
r

a
n
d

a

l
a
t
e
r

m
o
d
e
l

r
e
q
u
e
s
t

s
e
e

i
t
.

:
p
a
r
a
m

d
e
t
a
i
l
:

W
h
y

t
h
e

t
u
r
n

f
a
i
l
e
d
,

n
a
m
e
d

b
y

`
`
_
f
a
i
l
u
r
e
_
d
e
t
a
i
l
`
`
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

c
l
o
s
i
n
g

m
e
s
s
a
g
e
,

i
n

t
h
e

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
'
s

v
o
i
c
e
.

"
"
"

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
.
m
e
s
s
a
g
e
s

i
m
p
o
r
t

M
o
d
e
l
R
e
q
u
e
s
t
,

S
y
s
t
e
m
P
r
o
m
p
t
P
a
r
t

r
e
t
u
r
n

M
o
d
e
l
R
e
q
u
e
s
t
(

p
a
r
t
s
=
[
S
y
s
t
e
m
P
r
o
m
p
t
P
a
r
t
(
c
o
n
t
e
n
t
=
f
"
\
u
2
7
4
c

T
h
i
s

t
u
r
n

f
a
i
l
e
d
:

{
d
e
t
a
i
l
}
"
)
]

)

d
e
f

_
p
a
r
e
n
t
_
r
e
s
u
m
e
_
r
e
s
u
l
t
s
(

r
e
s
u
m
e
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
,

r
e
s
t
_
i
d
s
:

s
e
t
[
s
t
r
]
,

d
e
l
i
v
e
r
e
d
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

A
n
y
]
,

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
:

"
"
"
T
h
e

p
a
r
e
n
t

p
a
s
s
'
s

r
e
s
u
m
e

d
e
c
i
s
i
o
n
s

a
f
t
e
r

a
n
y

p
a
r
k
e
d

p
e
e
r
s

d
r
o
v
e
.

P
e
e
r

a
n
s
w
e
r
s

b
e
l
o
n
g

t
o

t
h
e

p
e
e
r
'
s

r
e
s
u
m
e
,

n
o
t

t
h
e

p
a
r
e
n
t
'
s
:

t
h
e

p
a
r
e
n
t
'
s

o
w
n

c
a
l
l
s

r
e
s
u
m
e

a
s

b
e
f
o
r
e
,

a
n
d

e
a
c
h

f
i
n
i
s
h
e
d

p
e
e
r

d
e
l
i
v
e
r
s

i
t
s

o
u
t
p
u
t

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

c
a
l
l
'
s

r
e
s
u
l
t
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
u
m
e
:

`
`
_
r
e
s
u
m
e
_
p
a
y
l
o
a
d
`
`
'
s

a
p
p
r
o
v
a
l
s

a
n
d

c
a
l
l
s
,

p
e
e
r
-
k
e
y
e
d

a
n
s
w
e
r
s

i
n
c
l
u
d
e
d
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
t
_
i
d
s
:

T
h
e

p
a
r
e
n
t
'
s

o
w
n

p
a
r
k
e
d

c
a
l
l

i
d
s
.

:
p
a
r
a
m

d
e
l
i
v
e
r
e
d
:

`
`
{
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
_
c
a
l
l
_
i
d
:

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
}
`
`

f
r
o
m

t
h
e

p
e
e
r
s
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
p
p
r
o
v
a
l
s
,

c
a
l
l
s
)
`
`

f
o
r

t
h
e

p
a
r
e
n
t
'
s

`
`
D
e
f
e
r
r
e
d
T
o
o
l
R
e
s
u
l
t
s
`
`
.

"
"
"

a
p
p
r
o
v
a
l
s

=

{

c
i
d
:

d
e
c
i
s
i
o
n

f
o
r

c
i
d
,

d
e
c
i
s
i
o
n

i
n

r
e
s
u
m
e
[
"
a
p
p
r
o
v
a
l
s
"
]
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

c
i
d

i
n

r
e
s
t
_
i
d
s

}

c
a
l
l
s

=

{

c
i
d
:

d
e
c
i
s
i
o
n

f
o
r

c
i
d
,

d
e
c
i
s
i
o
n

i
n

r
e
s
u
m
e
[
"
c
a
l
l
s
"
]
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

c
i
d

i
n

r
e
s
t
_
i
d
s

}

c
a
l
l
s
.
u
p
d
a
t
e
(
d
e
l
i
v
e
r
e
d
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
r
o
v
a
l
s
,

c
a
l
l
s

d
e
f

_
p
a
r
k
_
p
e
n
d
i
n
g
(
r
u
n
:

L
i
v
e
R
u
n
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
:

"
"
"
T
h
e

c
a
l
l
s

t
h
e

U
I

a
n
s
w
e
r
s

f
o
r

t
h
e

c
u
r
r
e
n
t

p
a
r
k
.

A

p
a
r
k
e
d

p
e
e
r
'
s

o
w
n

c
a
l
l
s

r
e
p
l
a
c
e

i
t
s

p
a
r
e
n
t
'
s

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

c
a
l
l
;

e
a
c
h

c
a
r
r
i
e
s

t
h
e

p
a
r
e
n
t

i
d
,

s
o

a

c
a
r
d

r
e
n
d
e
r
e
d

f
r
o
m

e
i
t
h
e
r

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

b
e

m
a
t
c
h
e
d

b
a
c
k

t
o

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

i
t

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
p
a
r
a
m

r
u
n
:

T
h
e

p
a
r
k
e
d

r
u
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

`
`
{
t
o
o
l
_
c
a
l
l
_
i
d
:

d
e
c
i
s
i
o
n
}
`
`

f
o
r

e
v
e
r
y

c
a
l
l

s
t
i
l
l

w
a
i
t
i
n
g
.

"
"
"

p
e
n
d
i
n
g

=

d
i
c
t
(
r
u
n
.
_
p
a
r
k
e
d
_
r
e
s
t
)

f
o
r

t
a
s
k
_
i
d
,

p
a
r
k
e
d

i
n

r
u
n
.
_
p
a
r
k
e
d
_
p
e
e
r
s
.
i
t
e
m
s
(
)
:

f
o
r

c
i
d
,

d
e
c
i
s
i
o
n

i
n

p
a
r
k
e
d
[
"
p
e
n
d
i
n
g
"
]
.
i
t
e
m
s
(
)
:

p
e
n
d
i
n
g
[
c
i
d
]

=

{
*
*
d
e
c
i
s
i
o
n
,

"
p
a
r
e
n
t
_
t
o
o
l
_
c
a
l
l
_
i
d
"
:

t
a
s
k
_
i
d
}

r
e
t
u
r
n

p
e
n
d
i
n
g

d
e
f

_
a
d
o
p
t
_
d
e
f
e
r
r
e
d
_
p
e
e
r
s
(

r
u
n
:

L
i
v
e
R
u
n
,

a
g
e
n
t
:

A
n
y
,

r
e
s
u
l
t
:

A
n
y
,

p
a
r
e
n
t
_
p
e
n
d
i
n
g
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
:

"
"
"
T
h
e

p
a
r
k
e
d

p
e
e
r
s

t
h
i
s

p
a
s
s

i
s

c
a
r
r
y
i
n
g
,

b
y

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

c
a
l
l

i
d
.

W
h
e
n

a

p
e
e
r

p
a
r
k
s

o
n

i
t
s

o
w
n

g
a
t
e
d

c
a
l
l
,

t
h
e

l
i
b
r
a
r
y

k
e
e
p
s

t
h
o
s
e

c
a
l
l
s

o
n

t
h
e

p
e
e
r
'
s

t
a
s
k

h
a
n
d
l
e

a
n
d

r
a
i
s
e
s

t
h
e

s
u
s
p
e
n
s
i
o
n

i
n
t
o

t
h
e

p
a
r
e
n
t

r
u
n
,

s
o

t
h
e

p
a
r
e
n
t
'
s

p
e
n
d
i
n
g

e
n
t
r
y

i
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

c
a
l
l

i
t
s
e
l
f
.

A
d
o
p
t
i
n
g

t
h
e

p
e
e
r

h
e
r
e

m
a
k
e
s

i
t
s

c
a
l
l
s

t
h
e

p
e
n
d
i
n
g

o
n
e
s

a
n
d

i
t
s

r
e
s
u
m
e

t
h
e

a
n
s
w
e
r
'
s

t
a
r
g
e
t
,

i
n
s
t
e
a
d

o
f

r
e
-
e
x
e
c
u
t
i
n
g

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
.

:
p
a
r
a
m

r
u
n
:

T
h
e

p
a
r
k
e
d

r
u
n

(
f
o
r

i
t
s

s
e
s
s
i
o
n

a
n
d

d
e
p
s
)
.

:
p
a
r
a
m

a
g
e
n
t
:

T
h
e

p
a
r
e
n
t

a
g
e
n
t

t
h
i
s

p
a
s
s

r
a
n

u
n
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

r
e
s
u
l
t
:

T
h
e

p
a
s
s

r
e
s
u
l
t

t
h
a
t

e
n
d
e
d

o
n

t
h
e

d
e
f
e
r
r
e
d

c
a
l
l
s
.

:
p
a
r
a
m

p
a
r
e
n
t
_
p
e
n
d
i
n
g
:

T
h
e

p
a
s
s
'
s

p
e
n
d
i
n
g

c
a
l
l
s
,

a
s

`
`
p
e
n
d
i
n
g
_
c
a
l
l
s
`
`

r
e
a
d
s

t
h
e
m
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
{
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
_
c
a
l
l
_
i
d
:

p
a
r
k
e
d

p
e
e
r
}
`
`

f
o
r

e
v
e
r
y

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

c
a
l
l

w
h
o
s
e

p
e
e
r

c
a
n

a
c
t
u
a
l
l
y

b
e

r
e
s
u
m
e
d
.

"
"
"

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

=

{

c
i
d
:

d
e
c

f
o
r

c
i
d
,

d
e
c

i
n

p
a
r
e
n
t
_
p
e
n
d
i
n
g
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

d
e
c
.
g
e
t
(
"
t
o
o
l
_
n
a
m
e
"
)

i
n

_
D
E
L
E
G
A
T
I
O
N
_
T
O
O
L
S

}

i
f

n
o
t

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
:

r
e
t
u
r
n

{
}

h
a
n
d
l
e
s

=

_
d
e
f
e
r
r
e
d
_
p
e
e
r
_
h
a
n
d
l
e
s
(

r
u
n
.
s
e
s
s
i
o
n
_
i
d
,

g
e
t
a
t
t
r
(
r
e
s
u
l
t
,

"
r
u
n
_
i
d
"
,

N
o
n
e
)

)

i
f

n
o
t

h
a
n
d
l
e
s
:

r
e
t
u
r
n

{
}

a
d
o
p
t
e
d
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

=

{
}

u
s
e
d
:

s
e
t
[
i
n
t
]

=

s
e
t
(
)

f
o
r

c
i
d
,

d
e
c
i
s
i
o
n

i
n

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
.
i
t
e
m
s
(
)
:

h
a
n
d
l
e

=

_
m
a
t
c
h
_
d
e
f
e
r
r
e
d
_
h
a
n
d
l
e
(
h
a
n
d
l
e
s
,

d
e
c
i
s
i
o
n
,

u
s
e
d
)

i
f

h
a
n
d
l
e

i
s

N
o
n
e
:

c
o
n
t
i
n
u
e

p
e
e
r
_
a
g
e
n
t

=

_
p
e
e
r
_
a
g
e
n
t
_
f
o
r
(
a
g
e
n
t
,

h
a
n
d
l
e
)

m
e
s
s
a
g
e
s

=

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
s
(
h
a
n
d
l
e
)

i
f

p
e
e
r
_
a
g
e
n
t

i
s

N
o
n
e

o
r

m
e
s
s
a
g
e
s

i
s

N
o
n
e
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
p
a
r
k
e
d

p
e
e
r

f
o
r

c
a
l
l

{
}

c
a
n
n
o
t

b
e

r
e
s
u
m
e
d

(
a
g
e
n
t
=
{
}
,

h
i
s
t
o
r
y
=
{
}
)
"
,

c
i
d
,

p
e
e
r
_
a
g
e
n
t

i
s

n
o
t

N
o
n
e
,

m
e
s
s
a
g
e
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
,

)

c
o
n
t
i
n
u
e

u
s
e
d
.
a
d
d
(
i
d
(
h
a
n
d
l
e
)
)

a
d
o
p
t
e
d
[
c
i
d
]

=

{

"
h
a
n
d
l
e
"
:

h
a
n
d
l
e
,

"
a
g
e
n
t
"
:

p
e
e
r
_
a
g
e
n
t
,

"
p
e
n
d
i
n
g
"
:

p
e
n
d
i
n
g
_
c
a
l
l
s
(
h
a
n
d
l
e
.
d
e
f
e
r
r
e
d
_
r
e
q
u
e
s
t
s
)
,

"
m
e
s
s
a
g
e
s
"
:

m
e
s
s
a
g
e
s
,

}

r
e
t
u
r
n

a
d
o
p
t
e
d

d
e
f

_
d
e
f
e
r
r
e
d
_
p
e
e
r
_
h
a
n
d
l
e
s
(
s
e
s
s
i
o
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
r
e
n
t
_
r
u
n
_
i
d
:

A
n
y
)

-
>

l
i
s
t
[
A
n
y
]
:

"
"
"
T
h
e

h
a
n
d
l
e
s

s
u
s
p
e
n
d
e
d

o
n

a

h
u
m
a
n

d
e
c
i
s
i
o
n

i
n

t
h
i
s

s
e
s
s
i
o
n
.

R
e
a
d

f
r
o
m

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

l
i
v
e

t
a
s
k

m
a
n
a
g
e
r
s
:

a

s
u
s
p
e
n
d
e
d

p
e
e
r
'
s

h
a
n
d
l
e

i
s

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
s

p
a
r
k
e
d

c
a
l
l
s

a
n
d

i
t
s

m
e
s
s
a
g
e

h
i
s
t
o
r
y

s
u
r
v
i
v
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
s
s
i
o
n
_
i
d
:

T
h
e

s
e
s
s
i
o
n

w
h
o
s
e

m
a
n
a
g
e
r
s

t
o

r
e
a
d
.

:
p
a
r
a
m

p
a
r
e
n
t
_
r
u
n
_
i
d
:

T
h
e

p
a
r
e
n
t

p
a
s
s
'
s

r
u
n

i
d
,

w
h
e
n

k
n
o
w
n
;

h
a
n
d
l
e
s

f
r
o
m

o
t
h
e
r

p
a
s
s
e
s

o
f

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

a
r
e

n
o
t

t
h
i
s

p
a
r
k
'
s

p
e
e
r
s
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

d
e
f
e
r
r
e
d

h
a
n
d
l
e
s
,

o
l
d
e
s
t

f
i
r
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
o
r
d
i
n
a
t
i
o
n
.
s
u
b
a
g
e
n
t
s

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
m
a
n
a
g
e
r
s

f
o
u
n
d
:

l
i
s
t
[
A
n
y
]

=

[
]

f
o
r

m
a
n
a
g
e
r

i
n

l
i
v
e
_
m
a
n
a
g
e
r
s
(
s
e
s
s
i
o
n
_
i
d
)
:

t
r
y
:

h
a
n
d
l
e
s

=

m
a
n
a
g
e
r
.
t
a
s
k
_
m
a
n
a
g
e
r
.
h
a
n
d
l
e
s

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

m
a
n
a
g
e
r

i
s

o
p
t
i
o
n
a
l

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
p
a
r
k
e
d

p
e
e
r

r
e
a
d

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

c
o
n
t
i
n
u
e

f
o
r

h
a
n
d
l
e

i
n

(
h
a
n
d
l
e
s

o
r

{
}
)
.
v
a
l
u
e
s
(
)
:

d
e
f
e
r
r
e
d

=

g
e
t
a
t
t
r
(
h
a
n
d
l
e
,

"
d
e
f
e
r
r
e
d
_
r
e
q
u
e
s
t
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

d
e
f
e
r
r
e
d

i
s

N
o
n
e
:

c
o
n
t
i
n
u
e

i
f

n
o
t

(

g
e
t
a
t
t
r
(
d
e
f
e
r
r
e
d
,

"
a
p
p
r
o
v
a
l
s
"
,

N
o
n
e
)

o
r

g
e
t
a
t
t
r
(
d
e
f
e
r
r
e
d
,

"
c
a
l
l
s
"
,

N
o
n
e
)

)
:

c
o
n
t
i
n
u
e

s
t
a
t
u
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
h
a
n
d
l
e
,

"
s
t
a
t
u
s
"
,

N
o
n
e
)

l
a
b
e
l

=

s
t
r
(
g
e
t
a
t
t
r
(
s
t
a
t
u
s
,

"
v
a
l
u
e
"
,

s
t
a
t
u
s
)
)

i
f

l
a
b
e
l

n
o
t

i
n

{
"
d
e
f
e
r
r
e
d
"
,

"
T
a
s
k
S
t
a
t
u
s
.
D
E
F
E
R
R
E
D
"
}
:

c
o
n
t
i
n
u
e

h
a
n
d
l
e
_
p
a
r
e
n
t

=

g
e
t
a
t
t
r
(
h
a
n
d
l
e
,

"
p
a
r
e
n
t
_
r
u
n
_
i
d
"
,

N
o
n
e
)

i
f

(

p
a
r
e
n
t
_
r
u
n
_
i
d

a
n
d

h
a
n
d
l
e
_
p
a
r
e
n
t

a
n
d

s
t
r
(
h
a
n
d
l
e
_
p
a
r
e
n
t
)

!
=

s
t
r
(
p
a
r
e
n
t
_
r
u
n
_
i
d
)

)
:

c
o
n
t
i
n
u
e

f
o
u
n
d
.
a
p
p
e
n
d
(
h
a
n
d
l
e
)

r
e
t
u
r
n

f
o
u
n
d

d
e
f

_
m
a
t
c
h
_
d
e
f
e
r
r
e
d
_
h
a
n
d
l
e
(

h
a
n
d
l
e
s
:

l
i
s
t
[
A
n
y
]
,

d
e
c
i
s
i
o
n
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
,

u
s
e
d
:

s
e
t
[
i
n
t
]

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
T
h
e

s
u
s
p
e
n
d
e
d

h
a
n
d
l
e

a

p
a
r
k
e
d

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

c
a
l
l

i
s

c
a
r
r
y
i
n
g
.

O
n
e

s
u
s
p
e
n
d
e
d

h
a
n
d
l
e

i
n

t
h
e

p
a
s
s

i
s

u
n
a
m
b
i
g
u
o
u
s
.

S
e
v
e
r
a
l

n
e
e
d

t
h
e

c
a
l
l
'
s

o
w
n

d
e
s
c
r
i
p
t
i
o
n

a
n
d

p
e
e
r

n
a
m
e

t
o

a
g
r
e
e

w
i
t
h

t
h
e

h
a
n
d
l
e
'
s
;

a
n
y
t
h
i
n
g

e
l
s
e

i
s

l
e
f
t

o
n

t
h
e

p
a
r
e
n
t
'
s

p
e
n
d
i
n
g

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

g
u
e
s
s
e
d
.

:
p
a
r
a
m

h
a
n
d
l
e
s
:

T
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

s
u
s
p
e
n
d
e
d

h
a
n
d
l
e
s
.

:
p
a
r
a
m

d
e
c
i
s
i
o
n
:

T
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

c
a
l
l
'
s

p
e
n
d
i
n
g

e
n
t
r
y
.

:
p
a
r
a
m

u
s
e
d
:

I
d
s

o
f

h
a
n
d
l
e
s

a
l
r
e
a
d
y

a
d
o
p
t
e
d

b
y

a
n

e
a
r
l
i
e
r

c
a
l
l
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

h
a
n
d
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

n
o
n
e

c
a
n

b
e

m
a
t
c
h
e
d

s
a
f
e
l
y
.

"
"
"

f
r
e
s
h

=

[
h

f
o
r

h

i
n

h
a
n
d
l
e
s

i
f

i
d
(
h
)

n
o
t

i
n

u
s
e
d
]

i
f

n
o
t

f
r
e
s
h
:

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

i
f

l
e
n
(
f
r
e
s
h
)

=
=

1
:

r
e
t
u
r
n

f
r
e
s
h
[
0
]

a
r
g
s

=

_
d
e
c
i
s
i
o
n
_
a
r
g
s
(
d
e
c
i
s
i
o
n
)

d
e
s
c
r
i
p
t
i
o
n

=

s
t
r
(
a
r
g
s
.
g
e
t
(
"
d
e
s
c
r
i
p
t
i
o
n
"
)

o
r

"
"
)

p
e
e
r
_
n
a
m
e

=

s
t
r
(
a
r
g
s
.
g
e
t
(
"
s
u
b
a
g
e
n
t
_
t
y
p
e
"
)

o
r

a
r
g
s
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
)

o
r

"
"
)

m
a
t
c
h
e
s

=

[
h

f
o
r

h

i
n

f
r
e
s
h

i
f

_
h
a
n
d
l
e
_
m
a
t
c
h
e
s
(
h
,

d
e
s
c
r
i
p
t
i
o
n
,

p
e
e
r
_
n
a
m
e
)
]

r
e
t
u
r
n

m
a
t
c
h
e
s
[
0
]

i
f

l
e
n
(
m
a
t
c
h
e
s
)

=
=

1

e
l
s
e

N
o
n
e

d
e
f

_
h
a
n
d
l
e
_
m
a
t
c
h
e
s
(
h
a
n
d
l
e
:

A
n
y
,

d
e
s
c
r
i
p
t
i
o
n
:

s
t
r
,

p
e
e
r
_
n
a
m
e
:

s
t
r
)

-
>

b
o
o
l
:

"
"
"
W
h
e
t
h
e
r

a

h
a
n
d
l
e

i
s

t
h
e

p
e
e
r

a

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

c
a
l
l

n
a
m
e
d
.

:
p
a
r
a
m

h
a
n
d
l
e
:

T
h
e

t
a
s
k

h
a
n
d
l
e

t
o

t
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

d
e
s
c
r
i
p
t
i
o
n
:

T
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

c
a
l
l
'
s

d
e
s
c
r
i
p
t
i
o
n
,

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
d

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
e
e
r
_
n
a
m
e
:

T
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

c
a
l
l
'
s

p
e
e
r

n
a
m
e
,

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
d

o
n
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
r
u
e

w
h
e
n

e
v
e
r
y

n
a
m
e
d

p
a
r
t

a
g
r
e
e
s

w
i
t
h

t
h
e

h
a
n
d
l
e
.

"
"
"

i
f

d
e
s
c
r
i
p
t
i
o
n
:

c
a
r
r
i
e
d

=

s
t
r
(
g
e
t
a
t
t
r
(
h
a
n
d
l
e
,

"
d
e
s
c
r
i
p
t
i
o
n
"
,

"
"
)

o
r

"
"
)

i
f

c
a
r
r
i
e
d

a
n
d

c
a
r
r
i
e
d

!
=

d
e
s
c
r
i
p
t
i
o
n
:

r
e
t
u
r
n

F
a
l
s
e

i
f

p
e
e
r
_
n
a
m
e
:

c
a
r
r
i
e
d
_
n
a
m
e

=

s
t
r
(
g
e
t
a
t
t
r
(
h
a
n
d
l
e
,

"
s
u
b
a
g
e
n
t
_
n
a
m
e
"
,

"
"
)

o
r

"
"
)

i
f

c
a
r
r
i
e
d
_
n
a
m
e

a
n
d

c
a
r
r
i
e
d
_
n
a
m
e

!
=

p
e
e
r
_
n
a
m
e
:

r
e
t
u
r
n

F
a
l
s
e

r
e
t
u
r
n

T
r
u
e

d
e
f

_
d
e
c
i
s
i
o
n
_
a
r
g
s
(
d
e
c
i
s
i
o
n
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

A
n
y
]
:

"
"
"
A

p
e
n
d
i
n
g

e
n
t
r
y
'
s

a
r
g
u
m
e
n
t
s

a
s

a

d
i
c
t
,

w
h
e
n

t
h
e
y

p
a
r
s
e

a
s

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

d
e
c
i
s
i
o
n
:

T
h
e

p
e
n
d
i
n
g

e
n
t
r
y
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

a
r
g
u
m
e
n
t
s
,

o
r

a
n

e
m
p
t
y

d
i
c
t

w
h
e
n

t
h
e
y

c
a
r
r
y

n
o

m
a
p
p
i
n
g
.

"
"
"

a
r
g
s

=

d
e
c
i
s
i
o
n
.
g
e
t
(
"
a
r
g
s
"
)

i
f

i
s
i
n
s
t
a
n
c
e
(
a
r
g
s
,

d
i
c
t
)
:

r
e
t
u
r
n

a
r
g
s

i
f

i
s
i
n
s
t
a
n
c
e
(
a
r
g
s
,

s
t
r
)
:

t
r
y
:

i
m
p
o
r
t

j
s
o
n

p
a
r
s
e
d

=

j
s
o
n
.
l
o
a
d
s
(
a
r
g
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

u
n
p
a
r
s
e
a
b
l
e

a
r
g
s

m
a
t
c
h

n
o
t
h
i
n
g

r
e
t
u
r
n

{
}

r
e
t
u
r
n

p
a
r
s
e
d

i
f

i
s
i
n
s
t
a
n
c
e
(
p
a
r
s
e
d
,

d
i
c
t
)

e
l
s
e

{
}

r
e
t
u
r
n

{
}

d
e
f

_
p
e
e
r
_
a
g
e
n
t
_
f
o
r
(
a
g
e
n
t
:

A
n
y
,

h
a
n
d
l
e
:

A
n
y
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
T
h
e

a
g
e
n
t

i
n
s
t
a
n
c
e

a

s
u
s
p
e
n
d
e
d

h
a
n
d
l
e
'
s

r
u
n

e
x
e
c
u
t
e
d

u
n
d
e
r
.

T
h
e

h
a
n
d
l
e

n
a
m
e
s

t
h
e

p
e
e
r
;

t
h
e

i
n
s
t
a
n
c
e

l
i
v
e
s

i
n

t
h
e

p
a
r
e
n
t

a
g
e
n
t
'
s

c
o
m
p
i
l
e
d

s
u
b
a
g
e
n
t
s
,

o
r

i
n

t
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

f
o
r

a

p
e
e
r

c
r
e
a
t
e
d

a
t

r
u
n

t
i
m
e
.

:
p
a
r
a
m

a
g
e
n
t
:

T
h
e

p
a
r
e
n
t

a
g
e
n
t

t
h
i
s

p
a
s
s

r
a
n

u
n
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

h
a
n
d
l
e
:

T
h
e

s
u
s
p
e
n
d
e
d

p
e
e
r
'
s

h
a
n
d
l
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

p
e
e
r

a
g
e
n
t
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

n
e
i
t
h
e
r

s
u
r
f
a
c
e

h
o
l
d
s

i
t
.

"
"
"

n
a
m
e

=

s
t
r
(
g
e
t
a
t
t
r
(
h
a
n
d
l
e
,

"
s
u
b
a
g
e
n
t
_
n
a
m
e
"
,

"
"
)

o
r

"
"
)

i
f

n
o
t

n
a
m
e
:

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

t
r
y
:

t
o
o
l
s
e
t
s

=

a
g
e
n
t
.
t
o
o
l
s
e
t
s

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

t
h
e

f
a
l
l
b
a
c
k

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
p
e
e
r

a
g
e
n
t

l
o
o
k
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

t
o
o
l
s
e
t
s

=

N
o
n
e

f
o
r

t
o
o
l
s
e
t

i
n

_
w
a
l
k
_
t
o
o
l
s
e
t
s
(
t
o
o
l
s
e
t
s
)
:

c
o
m
p
i
l
e
d

=

g
e
t
a
t
t
r
(
t
o
o
l
s
e
t
,

"
_
c
o
m
p
i
l
e
d
"
,

N
o
n
e
)

i
f

i
s
i
n
s
t
a
n
c
e
(
c
o
m
p
i
l
e
d
,

d
i
c
t
)

a
n
d

n
a
m
e

i
n

c
o
m
p
i
l
e
d
:

b
u
i
l
t

=

g
e
t
a
t
t
r
(
c
o
m
p
i
l
e
d
[
n
a
m
e
]
,

"
a
g
e
n
t
"
,

N
o
n
e
)

i
f

b
u
i
l
t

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
t
u
r
n

b
u
i
l
t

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
o
r
d
i
n
a
t
i
o
n
.
s
u
b
a
g
e
n
t
s

i
m
p
o
r
t

s
h
a
r
e
d
_
r
e
g
i
s
t
r
y

c
o
m
p
i
l
e
d
_
p
e
e
r

=

s
h
a
r
e
d
_
r
e
g
i
s
t
r
y
(
)
.
g
e
t
_
c
o
m
p
i
l
e
d
(
n
a
m
e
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

n
o

p
e
e
r

t
o

r
e
s
u
m
e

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
p
e
e
r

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

r
e
a
d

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

r
e
t
u
r
n

g
e
t
a
t
t
r
(
c
o
m
p
i
l
e
d
_
p
e
e
r
,

"
a
g
e
n
t
"
,

N
o
n
e
)

i
f

c
o
m
p
i
l
e
d
_
p
e
e
r

e
l
s
e

N
o
n
e

d
e
f

_
w
a
l
k
_
t
o
o
l
s
e
t
s
(
t
o
o
l
s
e
t
s
:

A
n
y
)

-
>

l
i
s
t
[
A
n
y
]
:

"
"
"
E
v
e
r
y

t
o
o
l
s
e
t

i
n

a

n
e
s
t
e
d

t
o
o
l
s
e
t

t
r
e
e
,

d
e
p
t
h

f
i
r
s
t
.

:
p
a
r
a
m

t
o
o
l
s
e
t
s
:

T
h
e

t
o
o
l
s
e
t
s

t
o

w
a
l
k
,

o
r

N
o
n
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

t
o
o
l
s
e
t
s
,

p
a
r
e
n
t
s

b
e
f
o
r
e

t
h
e
i
r

c
h
i
l
d
r
e
n
.

"
"
"

o
u
t
:

l
i
s
t
[
A
n
y
]

=

[
]

s
e
e
n
:

s
e
t
[
i
n
t
]

=

s
e
t
(
)

d
e
f

v
i
s
i
t
(
i
t
e
m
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

f
o
r

i
t
e
m

i
n

i
t
e
m
s

o
r

[
]
:

i
f

i
d
(
i
t
e
m
)

i
n

s
e
e
n
:

c
o
n
t
i
n
u
e

s
e
e
n
.
a
d
d
(
i
d
(
i
t
e
m
)
)

o
u
t
.
a
p
p
e
n
d
(
i
t
e
m
)

#

A

l
e
a
f

t
o
o
l
s
e
t

h
a
s

n
o

c
h
i
l
d
r
e
n

t
o

w
a
l
k
.

w
i
t
h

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
.
s
u
p
p
r
e
s
s
(
E
x
c
e
p
t
i
o
n
)
:

v
i
s
i
t
(
i
t
e
m
.
t
o
o
l
s
e
t
s
)

v
i
s
i
t
(
t
o
o
l
s
e
t
s
)

r
e
t
u
r
n

o
u
t

d
e
f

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
s
(
h
a
n
d
l
e
:

A
n
y
)

-
>

l
i
s
t
[
A
n
y
]

|

N
o
n
e
:

"
"
"
T
h
e

s
u
s
p
e
n
d
e
d

p
e
e
r

r
u
n
'
s

m
e
s
s
a
g
e
s
,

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
d

f
o
r

i
t
s

r
e
s
u
m
e
.

T
h
e

l
i
b
r
a
r
y

k
e
e
p
s

t
h
e
m

a
s

J
S
O
N

o
n

t
h
e

h
a
n
d
l
e
;

a

p
e
e
r

r
e
s
u
m
e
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
m

w
o
u
l
d

r
e
s
t
a
r
t

i
t
s

t
a
s
k

i
n
s
t
e
a
d

o
f

c
o
n
t
i
n
u
i
n
g

i
t
.

:
p
a
r
a
m

h
a
n
d
l
e
:

T
h
e

s
u
s
p
e
n
d
e
d

p
e
e
r
'
s

h
a
n
d
l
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

r
u
n
'
s

m
e
s
s
a
g
e
s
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

t
h
e

h
a
n
d
l
e

c
a
r
r
i
e
s

n
o
n
e

t
h
a
t

p
a
r
s
e
.

"
"
"

r
a
w

=

g
e
t
a
t
t
r
(
h
a
n
d
l
e
,

"
m
e
s
s
a
g
e
_
h
i
s
t
o
r
y
"
,

N
o
n
e
)

i
f

n
o
t

r
a
w
:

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

t
r
y
:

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
.
m
e
s
s
a
g
e
s

i
m
p
o
r
t

M
o
d
e
l
M
e
s
s
a
g
e
s
T
y
p
e
A
d
a
p
t
e
r

m
e
s
s
a
g
e
s

=

M
o
d
e
l
M
e
s
s
a
g
e
s
T
y
p
e
A
d
a
p
t
e
r
.
v
a
l
i
d
a
t
e
_
j
s
o
n
(

r
a
w
.
e
n
c
o
d
e
(
)

i
f

i
s
i
n
s
t
a
n
c
e
(
r
a
w
,

s
t
r
)

e
l
s
e

r
a
w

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
n

u
n
r
e
s
u
m
a
b
l
e

p
e
e
r

s
t
a
y
s

o
n

t
h
e

p
a
r
e
n
t

p
e
n
d
i
n
g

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
p
a
r
k
e
d

p
e
e
r

h
i
s
t
o
r
y

u
n
r
e
a
d
a
b
l
e
:

{
}
"
,

e
x
c
)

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

r
e
t
u
r
n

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
s
)

o
r

N
o
n
e

d
e
f

_
c
l
o
n
e
_
f
o
r
_
p
e
e
r
(
d
e
p
s
:

A
n
y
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
T
h
e

d
e
p
s

a

r
e
s
u
m
e
d

p
e
e
r

r
u
n
s

w
i
t
h
:

i
t
s

p
a
r
e
n
t

d
e
p
s
,

c
l
o
n
e
d
.

:
p
a
r
a
m

d
e
p
s
:

T
h
e

p
a
r
e
n
t

r
u
n
'
s

d
e
p
s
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

p
e
e
r
'
s

d
e
p
s
,

o
r

t
h
e

p
a
r
e
n
t
'
s

w
h
e
n

i
t

c
a
n
n
o
t

c
l
o
n
e
.

"
"
"

c
l
o
n
e

=

g
e
t
a
t
t
r
(
d
e
p
s
,

"
c
l
o
n
e
_
f
o
r
_
s
u
b
a
g
e
n
t
"
,

N
o
n
e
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
c
l
o
n
e
)
:

t
r
y
:

r
e
t
u
r
n

c
l
o
n
e
(
0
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

t
h
e

p
a
r
e
n
t

d
e
p
s

s
t
i
l
l

r
u
n

t
h
e

p
e
e
r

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
p
e
e
r

d
e
p
s

c
l
o
n
e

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

r
e
t
u
r
n

d
e
p
s

d
e
f

_
p
e
e
r
_
d
e
f
e
r
r
e
d
_
r
e
s
u
l
t
s
(
a
n
s
w
e
r
s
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
A

p
e
e
r

r
e
s
u
m
e
'
s

d
e
c
i
s
i
o
n
s
,

f
r
o
m

t
h
e

u
s
e
r
'
s

a
n
s
w
e
r
s

f
o
r

i
t
s

c
a
l
l
s
.

:
p
a
r
a
m

a
n
s
w
e
r
s
:

`
`
{
t
o
o
l
_
c
a
l
l
_
i
d
:

a
n
s
w
e
r
}
`
`

f
o
r

t
h
e

p
e
e
r
'
s

p
a
r
k
e
d

c
a
l
l
s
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

`
`
D
e
f
e
r
r
e
d
T
o
o
l
R
e
s
u
l
t
s
`
`

t
h
e

p
e
e
r
'
s

n
e
x
t

p
a
s
s

r
u
n
s

w
i
t
h
.

"
"
"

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
.
m
e
s
s
a
g
e
s

i
m
p
o
r
t

D
e
f
e
r
r
e
d
T
o
o
l
R
e
s
u
l
t
s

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
.
t
o
o
l
s

i
m
p
o
r
t

T
o
o
l
A
p
p
r
o
v
e
d
,

T
o
o
l
D
e
n
i
e
d
,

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

a
p
p
r
o
v
a
l
s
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

c
a
l
l
s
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

f
o
r

c
a
l
l
_
i
d
,

a
n
s
w
e
r

i
n

a
n
s
w
e
r
s
.
i
t
e
m
s
(
)
:

i
f

a
n
s
w
e
r
.
g
e
t
(
"
k
i
n
d
"
)

=
=

"
a
n
s
w
e
r
"
:

c
a
l
l
s
[
c
a
l
l
_
i
d
]

=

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
(
a
n
s
w
e
r
.
g
e
t
(
"
r
e
s
u
l
t
"
)
)

c
o
n
t
i
n
u
e

r
e
a
s
o
n

=

a
n
s
w
e
r
.
g
e
t
(
"
r
e
a
s
o
n
"
)

i
f

a
n
s
w
e
r
.
g
e
t
(
"
a
p
p
r
o
v
e
d
"
)
:

a
p
p
r
o
v
a
l
s
[
c
a
l
l
_
i
d
]

=

T
o
o
l
A
p
p
r
o
v
e
d
(
)

e
l
i
f

r
e
a
s
o
n
:

a
p
p
r
o
v
a
l
s
[
c
a
l
l
_
i
d
]

=

T
o
o
l
D
e
n
i
e
d
(
m
e
s
s
a
g
e
=
s
t
r
(
r
e
a
s
o
n
)
)

e
l
s
e
:

a
p
p
r
o
v
a
l
s
[
c
a
l
l
_
i
d
]

=

T
o
o
l
D
e
n
i
e
d
(
m
e
s
s
a
g
e
=
_
f
a
l
l
b
a
c
k
_
d
e
n
i
a
l
(
a
n
s
w
e
r
)
)

r
e
t
u
r
n

D
e
f
e
r
r
e
d
T
o
o
l
R
e
s
u
l
t
s
(
a
p
p
r
o
v
a
l
s
=
a
p
p
r
o
v
a
l
s
,

c
a
l
l
s
=
c
a
l
l
s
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
r
e
s
u
m
e
_
p
e
e
r
_
o
n
c
e
(

a
g
e
n
t
:

A
n
y
,

m
e
s
s
a
g
e
s
:

l
i
s
t
[
A
n
y
]
,

r
e
s
u
l
t
s
:

A
n
y
,

d
e
p
s
:

A
n
y
,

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
:

A
n
y

=

N
o
n
e
,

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
R
u
n

o
n
e

s
u
s
p
e
n
d
e
d

p
e
e
r

p
a
s
s

t
o

i
t
s

n
e
x
t

a
n
s
w
e
r

o
r

i
t
s

p
a
r
k
.

T
h
e

p
e
e
r
'
s

e
v
e
n
t
s

s
t
r
e
a
m

t
h
r
o
u
g
h

i
t
s

o
w
n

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

h
a
n
d
l
e
r
,

e
x
a
c
t
l
y

a
s

t
h
e
y

d
i
d

w
h
e
n

t
h
e

l
i
b
r
a
r
y

r
a
n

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
.

W
h
e
n

t
h
e

p
e
e
r

c
o
m
e
s

b
a
c
k

f
r
o
m

i
t
s

o
w
n

r
e
c
o
r
d
,

i
t
s

s
t
o
r
e
d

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

i
s

p
a
s
s
e
d

t
h
r
o
u
g
h
,

s
o

t
h
e

r
e
s
u
m
e
d

r
u
n

k
e
e
p
s

t
h
e

s
a
m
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

i
d

a
n
d

i
t
s

t
u
r
n
s

l
a
n
d

o
n

t
h
e

s
a
m
e

r
e
c
o
r
d

i
n
s
t
e
a
d

o
f

f
o
r
k
i
n
g

a

f
r
e
s
h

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
g
e
n
t
:

T
h
e

p
e
e
r

a
g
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
s
:

T
h
e

s
u
s
p
e
n
d
e
d

r
u
n
'
s

m
e
s
s
a
g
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
u
l
t
s
:

T
h
e

d
e
c
i
s
i
o
n
s

f
o
r

i
t
s

p
a
r
k
e
d

c
a
l
l
s
.

:
p
a
r
a
m

d
e
p
s
:

T
h
e

p
e
e
r
'
s

d
e
p
s

f
o
r

t
h
i
s

p
a
s
s
.

:
p
a
r
a
m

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
:

T
h
e

p
e
e
r
'
s

s
t
o
r
e
d

C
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
,

w
h
e
n

a
v
a
i
l
a
b
l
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

`
`
(
r
e
s
u
l
t
,

e
r
r
o
r
)
`
`

—

t
h
e

p
a
s
s

r
e
s
u
l
t
,

o
r

N
o
n
e

p
l
u
s

t
h
e

f
a
i
l
u
r
e

t
e
x
t

w
h
e
n

t
h
e

p
a
s
s

i
t
s
e
l
f

f
a
i
l
e
d
,

s
o

t
h
e

c
a
l
l
e
r

c
a
n

h
a
n
d

t
h
e

e
r
r
o
r

b
a
c
k

t
o

t
h
e

p
e
e
r

i
n
s
t
e
a
d

o
f

r
e
-
p
a
r
k
i
n
g

t
h
e

i
d
e
n
t
i
c
a
l

c
a
l
l

f
o
r
e
v
e
r
.

"
"
"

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
.
m
e
s
s
a
g
e
s

i
m
p
o
r
t

D
e
f
e
r
r
e
d
T
o
o
l
R
e
q
u
e
s
t
s

r
u
n
_
k
w
a
r
g
s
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

"
m
e
s
s
a
g
e
_
h
i
s
t
o
r
y
"
:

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
s
)
,

"
d
e
f
e
r
r
e
d
_
t
o
o
l
_
r
e
s
u
l
t
s
"
:

r
e
s
u
l
t
s
,

"
d
e
p
s
"
:

d
e
p
s
,

"
o
u
t
p
u
t
_
t
y
p
e
"
:

[
s
t
r
,

D
e
f
e
r
r
e
d
T
o
o
l
R
e
q
u
e
s
t
s
]
,

"
u
s
a
g
e
_
l
i
m
i
t
s
"
:

_
u
n
b
o
u
n
d
e
d
_
u
s
a
g
e
(
)
,

}

i
f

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

#

P
a
s
s
i
n
g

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

k
e
e
p
s

i
d
,

u
s
a
g
e

a
n
d

a
n
y

d
e
f
e
r
r
e
d

#

r
e
q
u
e
s
t
s

i
t

c
a
r
r
i
e
s
;

m
e
s
s
a
g
e
_
h
i
s
t
o
r
y

b
e
c
o
m
e
s

r
e
d
u
n
d
a
n
t

t
h
e
n
.

r
u
n
_
k
w
a
r
g
s
.
p
o
p
(
"
m
e
s
s
a
g
e
_
h
i
s
t
o
r
y
"
)

r
u
n
_
k
w
a
r
g
s
[
"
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
"
]

=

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

r
e
s
u
l
t

=

N
o
n
e

t
r
y
:

a
s
y
n
c

w
i
t
h

a
g
e
n
t
.
r
u
n
_
s
t
r
e
a
m
_
e
v
e
n
t
s
(
N
o
n
e
,

*
*
r
u
n
_
k
w
a
r
g
s
)

a
s

e
v
e
n
t
s
:

a
s
y
n
c

f
o
r

e
v
e
n
t

i
n

e
v
e
n
t
s
:

r
e
s
u
l
t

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
v
e
n
t
,

"
r
e
s
u
l
t
"
,

N
o
n
e
)

i
f

r
e
s
u
l
t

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

b
r
e
a
k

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

r
e
p
o
r
t
e
d

t
o

t
h
e

c
a
l
l
e
r

a
s

t
h
e

p
a
s
s

f
a
i
l
u
r
e

l
o
g
g
e
r
.
e
x
c
e
p
t
i
o
n
(
"
p
a
r
k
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
m
e

F
A
I
L
E
D
"
)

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
,

f
"
{
t
y
p
e
(
e
x
c
)
.
_
_
n
a
m
e
_
_
}
:

{
e
x
c
}
"

r
e
t
u
r
n

r
e
s
u
l
t
,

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
p
a
r
k
_
p
e
e
r
(
p
a
r
k
e
d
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
,

o
u
t
p
u
t
:

A
n
y
,

r
e
s
u
l
t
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
P
o
i
n
t

a

p
a
r
k
e
d

p
e
e
r

a
t

i
t
s

n
e
w

c
a
l
l
s
,

k
e
e
p
i
n
g

i
t
s

r
u
n

r
e
s
u
m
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

p
a
r
k
e
d
:

T
h
e

p
a
r
k
e
d

p
e
e
r

e
n
t
r
y

b
e
i
n
g

u
p
d
a
t
e
d
.

:
p
a
r
a
m

o
u
t
p
u
t
:

T
h
e

r
e
s
u
m
e
d

p
a
s
s
'
s

d
e
f
e
r
r
e
d

o
u
t
p
u
t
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
u
l
t
:

T
h
e

r
e
s
u
m
e
d

p
a
s
s

r
e
s
u
l
t
,

w
h
o
s
e

m
e
s
s
a
g
e
s

t
h
e

n
e
x
t

r
e
s
u
m
e

c
o
n
t
i
n
u
e
s

f
r
o
m
.

"
"
"

p
a
r
k
e
d
[
"
p
e
n
d
i
n
g
"
]

=

p
e
n
d
i
n
g
_
c
a
l
l
s
(
o
u
t
p
u
t
)

p
a
r
k
e
d
[
"
m
e
s
s
a
g
e
s
"
]

=

l
i
s
t
(
g
e
t
a
t
t
r
(
r
e
s
u
l
t
,

"
a
l
l
_
m
e
s
s
a
g
e
s
"
,

l
i
s
t
)
(
)
)

h
a
n
d
l
e

=

p
a
r
k
e
d
[
"
h
a
n
d
l
e
"
]

i
f

h
a
n
d
l
e

i
s

N
o
n
e
:

#

R
e
b
u
i
l
t

f
r
o
m

t
h
e

r
e
c
o
r
d

b
y

a

d
u
r
a
b
l
e

r
e
s
u
m
e
:

t
h
e

r
e
-
p
a
r
k

i
s

#

p
e
r
s
i
s
t
e
d

b
y

t
h
e

p
e
e
r
'
s

o
w
n

a
f
t
e
r
_
r
u
n
,

s
o

t
h
e
r
e

i
s

n
o

l
i
v
e

#

h
a
n
d
l
e

t
o

u
p
d
a
t
e
.

r
e
t
u
r
n

h
a
n
d
l
e
.
d
e
f
e
r
r
e
d
_
r
e
q
u
e
s
t
s

=

o
u
t
p
u
t

t
r
y
:

h
a
n
d
l
e
.
m
e
s
s
a
g
e
_
h
i
s
t
o
r
y

=

r
e
s
u
l
t
.
a
l
l
_
m
e
s
s
a
g
e
s
_
j
s
o
n
(
)
.
d
e
c
o
d
e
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

t
e
l
e
m
e
t
r
y

m
u
s
t

n
o
t

l
o
s
e

t
h
e

p
a
r
k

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
p
a
r
k
e
d

p
e
e
r

h
i
s
t
o
r
y

r
e
f
r
e
s
h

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
_
i
d

=

g
e
t
a
t
t
r
(
r
e
s
u
l
t
,

"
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
_
i
d
"
,

N
o
n
e
)

i
f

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
_
i
d
:

h
a
n
d
l
e
.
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
_
i
d

=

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
_
i
d

d
e
f

_
s
e
t
t
l
e
_
p
e
e
r
_
h
a
n
d
l
e
(
h
a
n
d
l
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
R
e
c
o
r
d

a

r
e
s
u
m
e
d

p
e
e
r
'
s

c
o
m
p
l
e
t
i
o
n

o
n

i
t
s

h
a
n
d
l
e
.

T
h
e

l
i
b
r
a
r
y
'
s

o
w
n

f
i
n
i
s
h

p
a
t
h

r
a
n

w
h
e
n

t
h
e

p
e
e
r

f
i
r
s
t

s
u
s
p
e
n
d
e
d
,

s
o

i
t
s

t
e
r
m
i
n
a
l

t
r
a
n
s
i
t
i
o
n

i
s

a
l
r
e
a
d
y

s
p
e
n
t
;

t
h
e

h
o
s
t

r
e
c
o
r
d
s

t
h
e

o
u
t
c
o
m
e

t
h
e

r
e
s
u
m
e

r
e
a
c
h
e
d

d
i
r
e
c
t
l
y
.

:
p
a
r
a
m

h
a
n
d
l
e
:

T
h
e

p
e
e
r
'
s

t
a
s
k

h
a
n
d
l
e
.

"
"
"

i
f

h
a
n
d
l
e

i
s

N
o
n
e
:

#

R
e
b
u
i
l
t

f
r
o
m

t
h
e

r
e
c
o
r
d

b
y

a

d
u
r
a
b
l
e

r
e
s
u
m
e
:

t
h
e
r
e

i
s

n
o

h
a
n
d
l
e

#

l
e
f
t

t
o

m
a
r
k
;

t
h
e

r
e
c
o
r
d

i
s

a
l
r
e
a
d
y

w
r
i
t
t
e
n

b
y

t
h
e

p
a
s
s

i
t
s
e
l
f
.

r
e
t
u
r
n

h
a
n
d
l
e
.
d
e
f
e
r
r
e
d
_
r
e
q
u
e
s
t
s

=

N
o
n
e

t
r
y
:

f
r
o
m

s
u
b
a
g
e
n
t
s
_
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
.
t
y
p
e
s

i
m
p
o
r
t

T
a
s
k
S
t
a
t
u
s

h
a
n
d
l
e
.
s
t
a
t
u
s

=

T
a
s
k
S
t
a
t
u
s
.
C
O
M
P
L
E
T
E
D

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

b
o
o
k
k
e
e
p
i
n
g

o
n
l
y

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
p
e
e
r

h
a
n
d
l
e

c
o
m
p
l
e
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

d
e
f

_
p
e
e
r
_
o
u
t
p
u
t
_
t
e
x
t
(
o
u
t
p
u
t
:

A
n
y
)

-
>

s
t
r
:

"
"
"
A

f
i
n
i
s
h
e
d

p
e
e
r
'
s

o
u
t
p
u
t

a
s

t
h
e

t
e
x
t

i
t
s

p
a
r
e
n
t

r
e
a
d
s
.

:
p
a
r
a
m

o
u
t
p
u
t
:

T
h
e

p
e
e
r

r
u
n
'
s

o
u
t
p
u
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

o
u
t
p
u
t

r
e
n
d
e
r
e
d

a
s

t
e
x
t
.

"
"
"

i
f

i
s
i
n
s
t
a
n
c
e
(
o
u
t
p
u
t
,

s
t
r
)
:

r
e
t
u
r
n

o
u
t
p
u
t

d
u
m
p

=

g
e
t
a
t
t
r
(
o
u
t
p
u
t
,

"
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
_
j
s
o
n
"
,

N
o
n
e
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
d
u
m
p
)
:

r
e
t
u
r
n

s
t
r
(
d
u
m
p
(
)
)

i
m
p
o
r
t

d
a
t
a
c
l
a
s
s
e
s

i
f

d
a
t
a
c
l
a
s
s
e
s
.
i
s
_
d
a
t
a
c
l
a
s
s
(
o
u
t
p
u
t
)

a
n
d

n
o
t

i
s
i
n
s
t
a
n
c
e
(
o
u
t
p
u
t
,

t
y
p
e
)
:

r
e
t
u
r
n

j
s
o
n
.
d
u
m
p
s
(
d
a
t
a
c
l
a
s
s
e
s
.
a
s
d
i
c
t
(
o
u
t
p
u
t
)
,

d
e
f
a
u
l
t
=
s
t
r
)

r
e
t
u
r
n

s
t
r
(
o
u
t
p
u
t
)

d
e
f

_
f
a
l
l
b
a
c
k
_
d
e
n
i
a
l
(
a
n
s
w
e
r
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
)

-
>

s
t
r
:

"
"
"
T
h
e

d
e
n
i
a
l

t
e
x
t

f
o
r

a

d
e
c
i
s
i
o
n

w
i
t
h

n
o

r
e
a
s
o
n

o
f

i
t
s

o
w
n
.

A

g
u
a
r
d

p
a
u
s
e

t
h
e

u
s
e
r

d
e
c
l
i
n
e
s

i
s

n
o
t

a

r
e
j
e
c
t
i
o
n

o
f

t
h
e

c
a
l
l
'
s

m
e
r
i
t
s
:

t
h
e

m
o
d
e
l

r
e
a
d
s

t
h
a
t

i
t

m
u
s
t

c
h
e
c
k

i
n

w
i
t
h

t
h
e

u
s
e
r

i
n
s
t
e
a
d

o
f

b
e
i
n
g

t
o
l
d

i
t
s

w
o
r
k

w
a
s

r
e
f
u
s
e
d
.

:
p
a
r
a
m

a
n
s
w
e
r
:

T
h
e

m
e
r
g
e
d

a
n
s
w
e
r

(
p
e
n
d
i
n
g

e
n
t
r
y

p
l
u
s

t
h
e

d
e
c
i
s
i
o
n
)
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

m
e
s
s
a
g
e

t
h
e

d
e
n
i
e
d

c
a
l
l

r
e
t
u
r
n
s

t
o

t
h
e

m
o
d
e
l
.

"
"
"

i
f

s
t
r
(
a
n
s
w
e
r
.
g
e
t
(
"
o
r
i
g
i
n
"
)

o
r

"
"
)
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
_
G
U
A
R
D
_
O
R
I
G
I
N
_
P
R
E
F
I
X
)
:

r
e
t
u
r
n

(

"
T
h
e

r
u
n
a
w
a
y

g
u
a
r
d

p
a
u
s
e
d

t
h
i
s

c
a
l
l
;

t
h
e

u
s
e
r

d
e
c
l
i
n
e
d

t
o

"

"
c
o
n
t
i
n
u
e

i
t

u
n
a
t
t
e
n
d
e
d
.
"

)

r
e
t
u
r
n

"
T
h
e

u
s
e
r

d
e
c
l
i
n
e
d

t
h
i
s

c
a
l
l
.
"

d
e
f

p
e
n
d
i
n
g
_
c
a
l
l
s
(
d
e
f
e
r
r
e
d
:

A
n
y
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
:

"
"
"
T
h
e

c
a
l
l
s

a

p
a
r
k
e
d

p
a
s
s

h
o
l
d
s
,

a
s

p
l
a
i
n

d
i
c
t
s
.

T
w
o

k
i
n
d
s

p
a
r
k
:

o
n
e

t
h
a
t

w
a
n
t
s

a

d
e
c
i
s
i
o
n

(
`
`
a
p
p
r
o
v
a
l
s
`
`
)

a
n
d

o
n
e

t
h
a
t

w
a
n
t
s

a
n

a
n
s
w
e
r

—

a
n

`
`
a
s
k
_
u
s
e
r
`
`

q
u
e
s
t
i
o
n

(
`
`
c
a
l
l
s
`
`
)
.

B
o
t
h

w
a
i
t

o
n

t
h
e

u
s
e
r
,

s
o

b
o
t
h

a
r
e

l
i
s
t
e
d
;

t
h
e

k
i
n
d

d
e
c
i
d
e
s

h
o
w

t
h
e

a
n
s
w
e
r

t
r
a
v
e
l
s
.

A

c
a
l
l
'
s

o
r
i
g
i
n

a
n
d

r
e
a
s
o
n

r
i
d
e

a
l
o
n
g

w
h
e
n

t
h
e

p
a
r
k

r
e
c
o
r
d
e
d

t
h
e
m
,

s
o

a

g
u
a
r
d

p
a
u
s
e

i
s

d
i
s
t
i
n
g
u
i
s
h
a
b
l
e

f
r
o
m

a

u
s
e
r

d
e
c
i
s
i
o
n

d
o
w
n
s
t
r
e
a
m
.

:
p
a
r
a
m

d
e
f
e
r
r
e
d
:

T
h
e

p
a
s
s
'
s

`
`
D
e
f
e
r
r
e
d
T
o
o
l
R
e
q
u
e
s
t
s
`
`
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
{
t
o
o
l
_
c
a
l
l
_
i
d
:

{
"
t
o
o
l
_
n
a
m
e
"
,

"
a
r
g
s
"
,

"
k
i
n
d
"
}
}
`
`

w
i
t
h

k
i
n
d

`
`
"
a
p
p
r
o
v
a
l
"
`
`

o
r

`
`
"
a
n
s
w
e
r
"
`
`
,

p
l
u
s

`
`
o
r
i
g
i
n
`
`
/
`
`
r
e
a
s
o
n
`
`

w
h
e
n

t
h
e

p
a
r
k

r
e
c
o
r
d
e
d

t
h
e
m
.

"
"
"

r
e
q
u
e
s
t
s
_
m
e
t
a

=

g
e
t
a
t
t
r
(
d
e
f
e
r
r
e
d
,

"
m
e
t
a
d
a
t
a
"
,

N
o
n
e
)

o
r

{
}

o
u
t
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

=

{
}

g
r
o
u
p
s

=

[

(
l
i
s
t
(
g
e
t
a
t
t
r
(
d
e
f
e
r
r
e
d
,

"
a
p
p
r
o
v
a
l
s
"
,

N
o
n
e
)

o
r

[
]
)
,

"
a
p
p
r
o
v
a
l
"
)
,

(
l
i
s
t
(
g
e
t
a
t
t
r
(
d
e
f
e
r
r
e
d
,

"
c
a
l
l
s
"
,

N
o
n
e
)

o
r

[
]
)
,

"
a
n
s
w
e
r
"
)
,

]

f
o
r

c
a
l
l
s
,

k
i
n
d

i
n

g
r
o
u
p
s
:

f
o
r

c
a
l
l

i
n

c
a
l
l
s
:

c
a
l
l
_
i
d

=

s
t
r
(
g
e
t
a
t
t
r
(
c
a
l
l
,

"
t
o
o
l
_
c
a
l
l
_
i
d
"
,

"
"
)
)

e
n
t
r
y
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

"
t
o
o
l
_
n
a
m
e
"
:

g
e
t
a
t
t
r
(
c
a
l
l
,

"
t
o
o
l
_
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
a
r
g
s
"
:

_
c
a
l
l
_
a
r
g
s
(
c
a
l
l
)
,

"
k
i
n
d
"
:

k
i
n
d
,

}

m
e
t
a
d
a
t
a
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

f
r
o
m
_
r
e
q
u
e
s
t
s

=

(

r
e
q
u
e
s
t
s
_
m
e
t
a
.
g
e
t
(
c
a
l
l
_
i
d
)

i
f

i
s
i
n
s
t
a
n
c
e
(
r
e
q
u
e
s
t
s
_
m
e
t
a
,

d
i
c
t
)

e
l
s
e

N
o
n
e

)

i
f

i
s
i
n
s
t
a
n
c
e
(
f
r
o
m
_
r
e
q
u
e
s
t
s
,

d
i
c
t
)
:

m
e
t
a
d
a
t
a
.
u
p
d
a
t
e
(
f
r
o
m
_
r
e
q
u
e
s
t
s
)

c
a
l
l
_
m
e
t
a

=

g
e
t
a
t
t
r
(
c
a
l
l
,

"
m
e
t
a
d
a
t
a
"
,

N
o
n
e
)

i
f

i
s
i
n
s
t
a
n
c
e
(
c
a
l
l
_
m
e
t
a
,

d
i
c
t
)
:

m
e
t
a
d
a
t
a
.
u
p
d
a
t
e
(
c
a
l
l
_
m
e
t
a
)

i
f

m
e
t
a
d
a
t
a
.
g
e
t
(
"
o
r
i
g
i
n
"
)
:

e
n
t
r
y
[
"
o
r
i
g
i
n
"
]

=

m
e
t
a
d
a
t
a
[
"
o
r
i
g
i
n
"
]

i
f

m
e
t
a
d
a
t
a
.
g
e
t
(
"
r
e
a
s
o
n
"
)
:

e
n
t
r
y
[
"
r
e
a
s
o
n
"
]

=

m
e
t
a
d
a
t
a
[
"
r
e
a
s
o
n
"
]

o
u
t
[
c
a
l
l
_
i
d
]

=

e
n
t
r
y

r
e
t
u
r
n

o
u
t

d
e
f

s
c
a
n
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
s
(
m
e
s
s
a
g
e
s
:

l
i
s
t
[
A
n
y
]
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
:

"
"
"
U
n
a
n
s
w
e
r
e
d

t
o
o
l

c
a
l
l
s

l
e
f
t

i
n

a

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
.

P
e
e
r
s

w
r
i
t
t
e
n

b
e
f
o
r
e

t
h
e
i
r

d
e
f
e
r
r
e
d

r
e
q
u
e
s
t
s

w
e
r
e

s
t
a
m
p
e
d

c
a
r
r
y

t
h
e

p
a
r
k

o
n
l
y

i
n

t
h
e
i
r

m
e
s
s
a
g
e

h
i
s
t
o
r
y
:

a

t
o
o
l

c
a
l
l

w
i
t
h

n
o

m
a
t
c
h
i
n
g

t
o
o
l

r
e
t
u
r
n

i
s

a

c
a
l
l

t
h
e

u
s
e
r

s
t
i
l
l

o
w
e
s

a

d
e
c
i
s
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

m
e
s
s
a
g
e
s
:

T
h
e

p
e
e
r
'
s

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
s
.

:
r
e
t
u
r
n
:

P
e
n
d
i
n
g

e
n
t
r
i
e
s

s
h
a
p
e
d

l
i
k
e

`
`
p
e
n
d
i
n
g
_
c
a
l
l
s
`
`
.

"
"
"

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
.
m
e
s
s
a
g
e
s

i
m
p
o
r
t

T
o
o
l
C
a
l
l
P
a
r
t
,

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
P
a
r
t

c
a
l
l
s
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

T
o
o
l
C
a
l
l
P
a
r
t
]

=

{
}

r
e
t
u
r
n
e
d
:

s
e
t
[
s
t
r
]

=

s
e
t
(
)

f
o
r

m
e
s
s
a
g
e

i
n

m
e
s
s
a
g
e
s
:

f
o
r

p
a
r
t

i
n

g
e
t
a
t
t
r
(
m
e
s
s
a
g
e
,

"
p
a
r
t
s
"
,

N
o
n
e
)

o
r

[
]
:

i
f

i
s
i
n
s
t
a
n
c
e
(
p
a
r
t
,

T
o
o
l
C
a
l
l
P
a
r
t
)
:

c
a
l
l
_
i
d

=

s
t
r
(
g
e
t
a
t
t
r
(
p
a
r
t
,

"
t
o
o
l
_
c
a
l
l
_
i
d
"
,

"
"
)

o
r

"
"
)

i
f

c
a
l
l
_
i
d
:

c
a
l
l
s
[
c
a
l
l
_
i
d
]

=

p
a
r
t

e
l
i
f

i
s
i
n
s
t
a
n
c
e
(
p
a
r
t
,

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
P
a
r
t
)
:

r
e
t
u
r
n
e
d
.
a
d
d
(
s
t
r
(
g
e
t
a
t
t
r
(
p
a
r
t
,

"
t
o
o
l
_
c
a
l
l
_
i
d
"
,

"
"
)

o
r

"
"
)
)

p
e
n
d
i
n
g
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

=

{
}

f
o
r

c
a
l
l
_
i
d
,

p
a
r
t

i
n

c
a
l
l
s
.
i
t
e
m
s
(
)
:

i
f

c
a
l
l
_
i
d

i
n

r
e
t
u
r
n
e
d
:

c
o
n
t
i
n
u
e

p
e
n
d
i
n
g
[
c
a
l
l
_
i
d
]

=

{

"
t
o
o
l
_
n
a
m
e
"
:

s
t
r
(
g
e
t
a
t
t
r
(
p
a
r
t
,

"
t
o
o
l
_
n
a
m
e
"
,

"
"
)

o
r

"
"
)
,

"
a
r
g
s
"
:

g
e
t
a
t
t
r
(
p
a
r
t
,

"
a
r
g
s
"
,

{
}
)

o
r

{
}
,

"
k
i
n
d
"
:

"
a
p
p
r
o
v
a
l
"
,

}

r
e
t
u
r
n

p
e
n
d
i
n
g

d
e
f

_
c
a
l
l
_
a
r
g
s
(
c
a
l
l
:

A
n
y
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
A

p
a
r
k
e
d

c
a
l
l
'
s

a
r
g
u
m
e
n
t
s
,

a
s

t
h
e

m
o
d
e
l

s
e
n
t

t
h
e
m
.
"
"
"

a
r
g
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
c
a
l
l
,

"
a
r
g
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

a
r
g
s

i
s

N
o
n
e
:

r
e
t
u
r
n

{
}

r
e
t
u
r
n

a
r
g
s

d
e
f

_
s
t
e
e
r
_
t
e
x
t
(
r
u
n
:

L
i
v
e
R
u
n
)

-
>

s
t
r
:

"
"
"
D
r
a
i
n

t
h
e

q
u
e
u
e
d

s
t
e
e
r
s

i
n
t
o

t
h
e

n
e
x
t

p
a
s
s
'
s

p
r
o
m
p
t
.

S
t
e
e
r
s

a
l
r
e
a
d
y

p
e
r
s
i
s
t
e
d

i
n
t
o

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

r
e
c
o
r
d

a
t

s
e
n
d

t
i
m
e

a
r
e

s
k
i
p
p
e
d
:

t
h
e
y

a
r
e

i
n

t
h
e

h
i
s
t
o
r
y

t
h
e

n
e
x
t

p
a
s
s

c
o
n
t
i
n
u
e
s

f
r
o
m
,

a
n
d

p
r
o
m
p
t
i
n
g

t
h
e
m

a
g
a
i
n

w
o
u
l
d

s
h
o
w

t
h
e

m
o
d
e
l

(
a
n
d

t
h
e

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
)

t
h
e

s
a
m
e

w
o
r
d
s

t
w
i
c
e
.

"
"
"

i
f

n
o
t

r
u
n
.
_
s
t
e
e
r
s
:

r
e
t
u
r
n

"
"

f
r
e
s
h
:

l
i
s
t
[
s
t
r
]

=

[
]

f
o
r

t
e
x
t

i
n

r
u
n
.
_
s
t
e
e
r
s
:

i
f

r
u
n
.
_
p
e
r
s
i
s
t
e
d
_
s
t
e
e
r
s

a
n
d

r
u
n
.
_
p
e
r
s
i
s
t
e
d
_
s
t
e
e
r
s
[
0
]

=
=

t
e
x
t
:

r
u
n
.
_
p
e
r
s
i
s
t
e
d
_
s
t
e
e
r
s
.
p
o
p
(
0
)

c
o
n
t
i
n
u
e

f
r
e
s
h
.
a
p
p
e
n
d
(
t
e
x
t
)

r
u
n
.
_
s
t
e
e
r
s
.
c
l
e
a
r
(
)

r
e
t
u
r
n

"
\
n
\
n
"
.
j
o
i
n
(
f
r
e
s
h
)

a
s
y
n
c

d
e
f

p
a
r
k
e
d
_
p
e
e
r
_
c
a
l
l
s
(

s
e
s
s
i
o
n
_
i
d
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
:

"
"
"
T
h
e

p
a
r
k
e
d

p
e
e
r

r
u
n
s

u
n
d
e
r

a

s
e
s
s
i
o
n
,

o
l
d
e
s
t

f
i
r
s
t
.

A

p
e
e
r
'
s

p
a
r
k

l
i
v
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

r
e
c
o
r
d
:

i
t
s

d
e
f
e
r
r
e
d

r
e
q
u
e
s
t
s

a
n
d

t
h
e

r
e
b
u
i
l
d

s
p
e
c

i
t
s

r
e
c
o
r
d
e
r

w
r
o
t
e
.

A

p
e
e
r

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

f
i
n
i
s
h
e
d

c
a
r
r
i
e
s

n
o

d
e
f
e
r
r
e
d

r
e
q
u
e
s
t
s

a
n
d

i
s

r
e
p
o
r
t
e
d

w
i
t
h

`
`
f
i
n
i
s
h
e
d
`
`

s
e
t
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

c
a
n

d
e
l
i
v
e
r

i
t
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
n
s
t
e
a
d

o
f

r
u
n
n
i
n
g

i
t

a
g
a
i
n
.

:
p
a
r
a
m

s
e
s
s
i
o
n
_
i
d
:

T
h
e

s
e
s
s
i
o
n

t
o

s
c
a
n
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
,

f
o
r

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
.

:
r
e
t
u
r
n
:

P
e
e
r

e
n
t
r
i
e
s
,

o
l
d
e
s
t

f
i
r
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
o
r
d
i
n
a
t
i
o
n
.
p
e
e
r
_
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

f
i
n
a
l
_
m
e
s
s
a
g
e
_
t
e
x
t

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
_
s
t
o
r
e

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
.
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
_
s
t
o
r
e

i
m
p
o
r
t

c
h
i
l
d
_
r
u
n
s

t
r
y
:

c
h
i
l
d
r
e
n

=

a
w
a
i
t

c
h
i
l
d
_
r
u
n
s
(
s
e
s
s
i
o
n
_
i
d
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
i
n
e
a
g
e

i
s

a
d
v
i
s
o
r
y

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
p
a
r
k
e
d

p
e
e
r

s
c
a
n

s
k
i
p
p
e
d

f
o
r

{
}
:

{
}
"
,

s
e
s
s
i
o
n
_
i
d
,

e
x
c
)

r
e
t
u
r
n

[
]

s
t
o
r
e

=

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
_
s
t
o
r
e
.
g
e
t
_
s
t
o
r
e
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

p
e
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

=

[
]

f
o
r

c
h
i
l
d

i
n

c
h
i
l
d
r
e
n
:

c
i
d

=

c
h
i
l
d
[
"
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
_
i
d
"
]

v
i
e
w

=

a
w
a
i
t

s
t
o
r
e
.
r
e
c
o
r
d
_
v
i
e
w
(
c
i
d
)

i
f

v
i
e
w

i
s

N
o
n
e
:

c
o
n
t
i
n
u
e

m
e
t
a
d
a
t
a

=

v
i
e
w
[
"
m
e
t
a
d
a
t
a
"
]

i
f

m
e
t
a
d
a
t
a
.
g
e
t
(
"
s
t
o
p
"
)
:

#

A

s
t
o
p
p
e
d

t
r
e
e
'
s

p
a
r
k
s

a
r
e

d
e
a
d

l
e
t
t
e
r
s
,

n
o
t

p
e
n
d
i
n
g

#

d
e
c
i
s
i
o
n
s
;

a

s
t
o
p

t
o
m
b
s
t
o
n
e
s

e
v
e
r
y

p
e
e
r

i
t

c
l
e
a
r
s
.

c
o
n
t
i
n
u
e

d
e
f
e
r
r
e
d

=

v
i
e
w
[
"
d
e
f
e
r
r
e
d
"
]

d
e
f
e
r
r
e
d
_
p
e
n
d
i
n
g

=

(

p
e
n
d
i
n
g
_
c
a
l
l
s
(
d
e
f
e
r
r
e
d
)

i
f

d
e
f
e
r
r
e
d

i
s

n
o
t

N
o
n
e

e
l
s
e

{
}

)

t
r
y
:

c
o
n
v

=

a
w
a
i
t

s
t
o
r
e
.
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
(
c
i
d
)

m
e
s
s
a
g
e
s

=

l
i
s
t
(
g
e
t
a
t
t
r
(
c
o
n
v
,

"
m
e
s
s
a
g
e
s
"
,

N
o
n
e
)

o
r

[
]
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

u
n
r
e
a
d
a
b
l
e

p
a
r
k
s

a
r
e

s
k
i
p
p
e
d
,

n
o
t

g
u
e
s
s
e
d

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
p
e
e
r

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

u
n
r
e
a
d
a
b
l
e

f
o
r

{
}
:

{
}
"
,

c
i
d
,

e
x
c
)

c
o
n
t
i
n
u
e

s
c
a
n
n
e
d
_
p
e
n
d
i
n
g

=

s
c
a
n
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
s
(
m
e
s
s
a
g
e
s
)

p
e
n
d
i
n
g

=

d
e
f
e
r
r
e
d
_
p
e
n
d
i
n
g

o
r

s
c
a
n
n
e
d
_
p
e
n
d
i
n
g

p
e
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
{

*
*
c
h
i
l
d
,

"
p
e
n
d
i
n
g
"
:

p
e
n
d
i
n
g
,

"
f
i
n
i
s
h
e
d
"
:

n
o
t

p
e
n
d
i
n
g
,

"
f
i
n
a
l
_
t
e
x
t
"
:

(

s
t
r
(
m
e
t
a
d
a
t
a
.
g
e
t
(
"
l
a
s
t
_
o
u
t
p
u
t
"
)

o
r

"
"
)

o
r

f
i
n
a
l
_
m
e
s
s
a
g
e
_
t
e
x
t
(
m
e
s
s
a
g
e
s
)

i
f

n
o
t

p
e
n
d
i
n
g

e
l
s
e

"
"

)
,

"
m
e
t
a
d
a
t
a
"
:

m
e
t
a
d
a
t
a
,

}
)

r
e
t
u
r
n

p
e
e
r
s

d
e
f

m
a
t
c
h
_
p
a
r
k
e
d
_
p
e
e
r
s
(

p
a
r
e
n
t
_
p
e
n
d
i
n
g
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

p
e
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

)

-
>

t
u
p
l
e
[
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

l
i
s
t
[
s
t
r
]
]
:

"
"
"
P
a
i
r

p
a
r
k
e
d

p
a
r
e
n
t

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

c
a
l
l
s

w
i
t
h

t
h
e
i
r

p
e
e
r
s
.

T
h
e

p
e
e
r
'
s

p
a
r
k

i
s

w
h
a
t

p
a
r
k
s

t
h
e

p
a
r
e
n
t
'
s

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

c
a
l
l
,

b
u
t

n
o

i
d

i
s

s
h
a
r
e
d

b
e
t
w
e
e
n

t
h
e

t
w
o

r
e
c
o
r
d
s
,

s
o

t
h
e

p
a
i
r
i
n
g

i
s

b
y

n
a
m
e

a
n
d

c
r
e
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

a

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

t
h
a
t

n
a
m
e
s

a

p
e
e
r

(
`
`
s
u
b
a
g
e
n
t
_
t
y
p
e
`
`
)

t
a
k
e
s

t
h
e

o
l
d
e
s
t

u
n
m
a
t
c
h
e
d

p
a
r
k
e
d

p
e
e
r

o
f

t
h
a
t

n
a
m
e
;

a
n
y
t
h
i
n
g

e
l
s
e

t
a
k
e
s

t
h
e

o
l
d
e
s
t

—

w
h
i
c
h

i
s

t
h
e

o
r
d
e
r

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
s

w
e
r
e

i
s
s
u
e
d

i
n
,

s
o

i
d
e
n
t
i
c
a
l

s
i
m
u
l
t
a
n
e
o
u
s

p
e
e
r
s

p
a
i
r

t
h
e

s
a
m
e

w
a
y
.

A

c
a
l
l

l
e
f
t

w
i
t
h
o
u
t

a

p
e
e
r

i
s

o
n
e

t
h
e

u
s
e
r

c
a
n

a
c
t

o
n

d
i
r
e
c
t
l
y

(
a

g
a
t
e

p
a
r
k

f
r
o
m

b
e
f
o
r
e

i
t
s

p
e
e
r

e
x
i
s
t
e
d
)
.

:
p
a
r
a
m

p
a
r
e
n
t
_
p
e
n
d
i
n
g
:

`
`
p
e
n
d
i
n
g
_
c
a
l
l
s
`
`

o
f

t
h
e

p
a
r
e
n
t
'
s

d
e
f
e
r
r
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
e
e
r
s
:

`
`
p
a
r
k
e
d
_
p
e
e
r
_
c
a
l
l
s
`
`

o
u
t
p
u
t
,

o
l
d
e
s
t

f
i
r
s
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

`
`
(
p
a
i
r
s
,

u
n
m
a
t
c
h
e
d
)
`
`

—

e
a
c
h

p
a
i
r

c
a
r
r
i
e
s

t
h
e

p
a
r
e
n
t

c
a
l
l

i
d
,

t
h
e

p
e
e
r
'
s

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

i
d
,

a
g
e
n
t

n
a
m
e
,

p
e
n
d
i
n
g

c
a
l
l
s

a
n
d

f
i
n
i
s
h

s
t
a
t
e
;

u
n
m
a
t
c
h
e
d

i
s

t
h
e

l
e
f
t
o
v
e
r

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

c
a
l
l

i
d
s
.

"
"
"

p
a
i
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

=

[
]

u
n
m
a
t
c
h
e
d
:

l
i
s
t
[
s
t
r
]

=

[
]

r
e
m
a
i
n
i
n
g

=

l
i
s
t
(
p
e
e
r
s
)

f
o
r

c
a
l
l
_
i
d
,

c
a
l
l

i
n

p
a
r
e
n
t
_
p
e
n
d
i
n
g
.
i
t
e
m
s
(
)
:

i
f

(
c
a
l
l
.
g
e
t
(
"
t
o
o
l
_
n
a
m
e
"
)

o
r

"
"
)

n
o
t

i
n

_
D
E
L
E
G
A
T
I
O
N
_
T
O
O
L
S
:

c
o
n
t
i
n
u
e

a
r
g
s

=

_
d
e
c
i
s
i
o
n
_
a
r
g
s
(
c
a
l
l
)

n
a
m
e

=

s
t
r
(
a
r
g
s
.
g
e
t
(
"
s
u
b
a
g
e
n
t
_
t
y
p
e
"
)

o
r

a
r
g
s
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
)

o
r

"
"
)
.
s
t
r
i
p
(
)

i
n
d
e
x

=

N
o
n
e

i
f

n
a
m
e
:

f
o
r

i
,

p
e
e
r

i
n

e
n
u
m
e
r
a
t
e
(
r
e
m
a
i
n
i
n
g
)
:

i
f

s
t
r
(
p
e
e
r
.
g
e
t
(
"
a
g
e
n
t
_
n
a
m
e
"
)

o
r

"
"
)
.
s
t
r
i
p
(
)

=
=

n
a
m
e
:

i
n
d
e
x

=

i

b
r
e
a
k

e
l
i
f

r
e
m
a
i
n
i
n
g
:

i
n
d
e
x

=

0

i
f

i
n
d
e
x

i
s

N
o
n
e
:

u
n
m
a
t
c
h
e
d
.
a
p
p
e
n
d
(
c
a
l
l
_
i
d
)

c
o
n
t
i
n
u
e

p
a
i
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
{
"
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
_
i
d
"
:

c
a
l
l
_
i
d
,

*
*
r
e
m
a
i
n
i
n
g
.
p
o
p
(
i
n
d
e
x
)
}
)

r
e
t
u
r
n

p
a
i
r
s
,

u
n
m
a
t
c
h
e
d

a
s
y
n
c

d
e
f

m
e
r
g
e
d
_
p
e
n
d
i
n
g
_
c
a
l
l
s
(

s
e
s
s
i
o
n
_
i
d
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
,

p
a
r
e
n
t
_
p
e
n
d
i
n
g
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

)

-
>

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
:

"
"
"
P
a
r
e
n
t
'
s

p
a
r
k
e
d

c
a
l
l
s

w
i
t
h

p
e
e
r

p
a
r
k
e
d

c
a
l
l
s

s
u
b
s
t
i
t
u
t
e
d

i
n
.

D
e
l
e
g
a
t
i
o
n

c
a
l
l
s

w
h
o
s
e

p
e
e
r

i
s

i
t
s
e
l
f

p
a
r
k
e
d

a
r
e

r
e
p
l
a
c
e
d

b
y

t
h
e

p
e
e
r
'
s

o
w
n

c
a
l
l
s
,

e
a
c
h

c
a
r
r
y
i
n
g

`
`
p
a
r
e
n
t
_
t
o
o
l
_
c
a
l
l
_
i
d
`
`

—

e
x
a
c
t
l
y

w
h
a
t

a

l
i
v
e

p
a
r
k

s
h
o
w
s
.

A
n
y
t
h
i
n
g

t
h
a
t

f
a
i
l
s

t
o

p
a
i
r

i
s

l
e
f
t

a
s

t
h
e

p
a
r
e
n
t
'
s

o
w
n

c
a
r
d
,

n
e
v
e
r

h
i
d
d
e
n
.

"
"
"

t
r
y
:

p
e
e
r
s

=

a
w
a
i
t

p
a
r
k
e
d
_
p
e
e
r
_
c
a
l
l
s
(
s
e
s
s
i
o
n
_
i
d
,

r
o
o
t
_
d
i
r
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
t
a
t
u
s

m
u
s
t

n
o
t

5
0
0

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
p
e
e
r

m
e
r
g
e

s
k
i
p
p
e
d

f
o
r

{
}
:

{
}
"
,

s
e
s
s
i
o
n
_
i
d
,

e
x
c
)

r
e
t
u
r
n

[

{
"
t
o
o
l
_
c
a
l
l
_
i
d
"
:

c
i
d
,

*
*
d
e
c
i
s
i
o
n
}

f
o
r

c
i
d
,

d
e
c
i
s
i
o
n

i
n

p
a
r
e
n
t
_
p
e
n
d
i
n
g
.
i
t
e
m
s
(
)

]

p
a
i
r
s
,

_

=

m
a
t
c
h
_
p
a
r
k
e
d
_
p
e
e
r
s
(
p
a
r
e
n
t
_
p
e
n
d
i
n
g
,

p
e
e
r
s
)

m
e
r
g
e
d

=

d
i
c
t
(
p
a
r
e
n
t
_
p
e
n
d
i
n
g
)

f
o
r

p
a
i
r

i
n

p
a
i
r
s
:

i
f

p
a
i
r
[
"
f
i
n
i
s
h
e
d
"
]
:

c
o
n
t
i
n
u
e

m
e
r
g
e
d
.
p
o
p
(
p
a
i
r
[
"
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
_
i
d
"
]
,

N
o
n
e
)

f
o
r

c
i
d
,

d
e
c
i
s
i
o
n

i
n

p
a
i
r
[
"
p
e
n
d
i
n
g
"
]
.
i
t
e
m
s
(
)
:

m
e
r
g
e
d
[
c
i
d
]

=

{

*
*
d
e
c
i
s
i
o
n
,

"
p
a
r
e
n
t
_
t
o
o
l
_
c
a
l
l
_
i
d
"
:

p
a
i
r
[
"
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
_
i
d
"
]
,

}

r
e
t
u
r
n

[

{
"
t
o
o
l
_
c
a
l
l
_
i
d
"
:

c
i
d
,

*
*
d
e
c
i
s
i
o
n
}

f
o
r

c
i
d
,

d
e
c
i
s
i
o
n

i
n

m
e
r
g
e
d
.
i
t
e
m
s
(
)

]

d
e
f

g
e
t
(
s
e
s
s
i
o
n
_
i
d
:

s
t
r

|

N
o
n
e
)

-
>

L
i
v
e
R
u
n

|

N
o
n
e
:

"
"
"
T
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

l
i
v
e

r
u
n
,

w
h
e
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

o
w
n
s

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

s
e
s
s
i
o
n
_
i
d
:

T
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

i
d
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
u
n
,

o
r

`
`
N
o
n
e
`
`

—

w
h
i
c
h

i
n
c
l
u
d
e
s

a

r
u
n

t
h
a
t

f
i
n
i
s
h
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
e
d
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
l
o
a
d

r
e
b
u
i
l
d
s

t
h
e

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

f
r
o
m

t
h
e

s
t
o
r
e

i
n
s
t
e
a
d
.

"
"
"

i
f

n
o
t

s
e
s
s
i
o
n
_
i
d
:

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

r
e
t
u
r
n

_
r
u
n
s
.
g
e
t
(
s
e
s
s
i
o
n
_
i
d
)

d
e
f

r
e
g
i
s
t
e
r
(
r
u
n
:

L
i
v
e
R
u
n
)

-
>

L
i
v
e
R
u
n
:

"
"
"
R
e
m
e
m
b
e
r

a

s
e
s
s
i
o
n
'
s

r
u
n

s
o

l
a
t
e
r

r
e
q
u
e
s
t
s

r
e
a
c
h

i
t
.
"
"
"

_
r
u
n
s
[
r
u
n
.
s
e
s
s
i
o
n
_
i
d
]

=

r
u
n

_
p
u
b
l
i
s
h
_
l
i
v
e
_
s
e
t
(
)

r
e
t
u
r
n

r
u
n

d
e
f

l
a
s
t
_
s
t
a
t
u
s
(
s
e
s
s
i
o
n
_
i
d
:

s
t
r

|

N
o
n
e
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

A
n
y
]

|

N
o
n
e
:

"
"
"
T
h
e

o
u
t
c
o
m
e

a

f
i
n
i
s
h
e
d

r
u
n

l
e
f
t

b
e
h
i
n
d
,

i
f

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

k
e
p
t

i
t
.

:
p
a
r
a
m

s
e
s
s
i
o
n
_
i
d
:

T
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

i
d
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
t
a
t
u
s

t
h
e

r
u
n

e
n
d
e
d

w
i
t
h
,

o
r

`
`
N
o
n
e
`
`

w
h
e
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

n
e
v
e
r

o
w
n
e
d

a

r
u
n

f
o
r

i
t
,

o
r

h
a
s

s
i
n
c
e

e
v
i
c
t
e
d

i
t
.

"
"
"

i
f

n
o
t

s
e
s
s
i
o
n
_
i
d
:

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

r
e
t
u
r
n

_
o
u
t
c
o
m
e
s
.
g
e
t
(
s
e
s
s
i
o
n
_
i
d
)

a
s
y
n
c

d
e
f

d
u
r
a
b
l
e
_
p
e
n
d
i
n
g
_
s
t
a
t
u
s
(

s
e
s
s
i
o
n
_
i
d
:

s
t
r

|

N
o
n
e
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

|

N
o
n
e
:

"
"
"
T
h
e

w
a
i
t
i
n
g

s
t
a
t
u
s

f
o
r

a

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

p
a
r
k
e
d

w
i
t
h

n
o

l
i
v
e

r
u
n
.

A

r
u
n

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

s
u
r
v
i
v
e
s

a

r
e
s
t
a
r
t

o
n
l
y

i
n

i
t
s

r
e
c
o
r
d
:

t
h
e

p
a
r
k
e
d

c
a
l
l
s

r
i
d
e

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
,

n
o
t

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
.

T
h
e

s
t
a
t
u
s

a
n
s
w
e
r
s

w
i
t
h

t
h
e

s
a
m
e

s
h
a
p
e

a

l
i
v
e

p
a
r
k
e
d

r
u
n

r
e
p
o
r
t
s

—

`
`
l
i
v
e
`
`
,

`
`
s
t
a
t
e
:

"
w
a
i
t
i
n
g
"
`
`
,

a
n
d

t
h
e

p
e
n
d
i
n
g

c
a
l
l
s

—

s
o

t
h
e

b
r
o
w
s
e
r
'
s

r
e
s
t
o
r
e

r
e
b
u
i
l
d
s

i
t
s

a
p
p
r
o
v
a
l

c
a
r
d
s

a
s

a
n
s
w
e
r
a
b
l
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

e
x
p
i
r
i
n
g

t
h
e
m
.

`
`
N
o
n
e
`
`

w
h
e
n

t
h
e

r
e
c
o
r
d

c
a
r
r
i
e
s

n
o

p
a
r
k
e
d

c
a
l
l
s
.

:
p
a
r
a
m

s
e
s
s
i
o
n
_
i
d
:

T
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

i
d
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
,

f
o
r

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

w
a
i
t
i
n
g

s
t
a
t
u
s
,

o
r

`
`
N
o
n
e
`
`

w
h
e
n

n
o
t
h
i
n
g

i
s

p
a
r
k
e
d
.

"
"
"

i
f

n
o
t

s
e
s
s
i
o
n
_
i
d
:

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
_
s
t
o
r
e

s
t
o
r
e

=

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
_
s
t
o
r
e
.
g
e
t
_
s
t
o
r
e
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

=

a
w
a
i
t

s
t
o
r
e
.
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
(
s
e
s
s
i
o
n
_
i
d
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
t
a
t
u
s

r
e
a
d

m
u
s
t

n
o
t

5
0
0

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
d
u
r
a
b
l
e

p
e
n
d
i
n
g

r
e
a
d

s
k
i
p
p
e
d

f
o
r

{
}
:

{
}
"
,

s
e
s
s
i
o
n
_
i
d
,

e
x
c

)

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

p
a
r
k
e
d

=

g
e
t
a
t
t
r
(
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
,

"
d
e
f
e
r
r
e
d
_
t
o
o
l
_
r
e
q
u
e
s
t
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

p
a
r
k
e
d

i
s

N
o
n
e
:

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

p
e
n
d
i
n
g

=

p
e
n
d
i
n
g
_
c
a
l
l
s
(
p
a
r
k
e
d
)

i
f

n
o
t

p
e
n
d
i
n
g
:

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

m
e
r
g
e
d

=

a
w
a
i
t

m
e
r
g
e
d
_
p
e
n
d
i
n
g
_
c
a
l
l
s
(
s
e
s
s
i
o
n
_
i
d
,

r
o
o
t
_
d
i
r
,

p
e
n
d
i
n
g
)

i
f

n
o
t

m
e
r
g
e
d
:

#

N
o
t
h
i
n
g

t
h
e

u
s
e
r

c
a
n

a
n
s
w
e
r
:

a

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

w
h
o
s
e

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
r
a
s
h

o
w
n
s

n
o

c
a
r
d
,

a
n
d

d
e
l
i
v
e
r
i
e
s

a
r
e

t
h
e

r
e
s
u
m
e
'
s

#

j
o
b
.

R
e
p
o
r
t

t
h
e

p
a
r
k

a
s

w
a
i
t
i
n
g

w
i
t
h

n
o

p
e
n
d
i
n
g

s
o

a

f
o
l
l
o
w
i
n
g

#

s
t
a
t
u
s

p
o
l
l

i
s

h
o
n
e
s
t

a
b
o
u
t

t
h
e
r
e

b
e
i
n
g

n
o
t
h
i
n
g

t
o

c
l
i
c
k
.

m
e
r
g
e
d

=

[
]

r
e
t
u
r
n

{

"
l
i
v
e
"
:

T
r
u
e
,

"
s
t
a
t
e
"
:

"
w
a
i
t
i
n
g
"
,

"
d
e
t
a
i
l
"
:

"
w
a
i
t
i
n
g

o
n

a
p
p
r
o
v
a
l
"
,

"
o
u
t
c
o
m
e
"
:

N
o
n
e
,

"
g
e
n
e
r
a
t
i
o
n
"
:

0
,

"
s
t
e
e
r
i
n
g
"
:

[
]
,

"
p
e
n
d
i
n
g
"
:

l
i
s
t
(
m
e
r
g
e
d
)
,

}

a
s
y
n
c

d
e
f

d
u
r
a
b
l
e
_
s
t
o
p
_
s
t
a
t
u
s
(

s
e
s
s
i
o
n
_
i
d
:

s
t
r

|

N
o
n
e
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

|

N
o
n
e
:

"
"
"
T
h
e

c
a
n
c
e
l
l
e
d

s
t
a
t
u
s

f
o
r

a

s
e
s
s
i
o
n

w
h
o
s
e

p
a
r
k

a

r
e
s
t
a
r
t

s
t
r
a
n
d
e
d
.

S
t
o
p
p
i
n
g

a

d
u
r
a
b
l
y

p
a
r
k
e
d

r
u
n

r
e
c
o
r
d
s

t
h
e

s
t
o
p

o
n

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

r
e
c
o
r
d

(
s
e
e

`
`
S
e
s
s
i
o
n
S
t
o
r
e
.
s
t
o
p
_
p
a
r
k
e
d
`
`
)
;

t
h
i
s

r
e
a
d
s

i
t

b
a
c
k

s
o

t
h
e

b
r
o
w
s
e
r

r
e
p
o
r
t
s

t
h
e

s
a
m
e

c
a
n
c
e
l
l
e
d

o
u
t
c
o
m
e

a

l
i
v
e

s
t
o
p

l
e
a
v
e
s

b
e
h
i
n
d
,

i
n
s
t
e
a
d

o
f

n
o
t
h
i
n
g

(
o
r

r
e
-
p
r
e
s
e
n
t
i
n
g

t
h
e

d
e
c
i
s
i
o
n
)
.

T
h
e

m
a
r
k
e
r

i
s

d
r
o
p
p
e
d

b
y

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

n
e
x
t

s
a
v
e
,

s
o

a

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

h
a
s

t
u
r
n
e
d

s
i
n
c
e

t
h
e

s
t
o
p

r
e
p
o
r
t
s

i
t
s

n
e
x
t

s
t
a
t
e
,

n
o
t

t
h
i
s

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

s
e
s
s
i
o
n
_
i
d
:

T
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

i
d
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
,

f
o
r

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

c
a
n
c
e
l
l
e
d

s
t
a
t
u
s
,

o
r

`
`
N
o
n
e
`
`

w
h
e
n

n
o

s
t
o
p

i
s

r
e
c
o
r
d
e
d
.

"
"
"

i
f

n
o
t

s
e
s
s
i
o
n
_
i
d
:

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
_
s
t
o
r
e

s
t
o
r
e

=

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
_
s
t
o
r
e
.
g
e
t
_
s
t
o
r
e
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

m
a
r
k
e
r

=

a
w
a
i
t

s
t
o
r
e
.
s
t
o
p
_
m
a
r
k
e
r
(
s
e
s
s
i
o
n
_
i
d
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
t
a
t
u
s

r
e
a
d

m
u
s
t

n
o
t

5
0
0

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
d
u
r
a
b
l
e

s
t
o
p

r
e
a
d

s
k
i
p
p
e
d

f
o
r

{
}
:

{
}
"
,

s
e
s
s
i
o
n
_
i
d
,

e
x
c
)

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

i
f

m
a
r
k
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
t
a
i
l

=

s
t
r
(
m
a
r
k
e
r
.
g
e
t
(
"
d
e
t
a
i
l
"
)

o
r

"
s
t
o
p
p
e
d

b
y

u
s
e
r
"
)

r
e
t
u
r
n

{

"
l
i
v
e
"
:

F
a
l
s
e
,

"
s
t
a
t
e
"
:

"
c
a
n
c
e
l
l
e
d
"
,

"
d
e
t
a
i
l
"
:

d
e
t
a
i
l
,

"
o
u
t
c
o
m
e
"
:

{
"
k
i
n
d
"
:

"
r
u
n
"
,

"
d
e
t
a
i
l
"
:

d
e
t
a
i
l
,

"
s
u
c
c
e
s
s
"
:

F
a
l
s
e
}
,

"
g
e
n
e
r
a
t
i
o
n
"
:

0
,

"
s
t
e
e
r
i
n
g
"
:

[
]
,

}

