
#

T
e
c
h
n
i
c
a
l

D
o
m
a
i
n

O
v
e
r
v
i
e
w

T
h
i
s

d
o
c
u
m
e
n
t

c
a
p
t
u
r
e
s

t
h
e

t
e
c
h
n
i
c
a
l

d
o
m
a
i
n

c
o
n
c
e
p
t
s

t
h
a
t

d
e
f
i
n
e

t
h
e

o
p
e
r
a
t
i
o
n
a
l

b
o
u
n
d
a
r
i
e
s

a
n
d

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

d
e
t
a
i
l
s

o
f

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

s
y
s
t
e
m
.

#
#

1
.

C
o
r
e

T
e
c
h
n
i
c
a
l

C
o
m
p
o
n
e
n
t
s

T
h
e

c
o
m
p
o
n
e
n
t
s

a

t
u
r
n

i
s

a
s
s
e
m
b
l
e
d

f
r
o
m
.

#
#
#

A
g
e
n
t

S
y
s
t
e
m

A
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

T
h
e

s
y
s
t
e
m

o
p
e
r
a
t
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

t
h
a
t

i
n
c
l
u
d
e
s
:

-

*
*
g
e
n
e
r
a
l
*
*

-

T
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
:

t
a
l
k
s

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

a
n
d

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

o
t
h
e
r
s

w
h
e
n

t
h
e

w
o
r
k

n
e
e
d
s

t
h
e
m

-

*
*
p
l
a
n
n
e
r
*
*

-

B
r
e
a
k
s

c
o
m
p
l
e
x

w
o
r
k

i
n
t
o

s
t
e
p
s

-

*
*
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
*
*

-

M
a
k
e
s

t
h
e

c
o
d
e

e
d
i
t
s

a
n
d

r
u
n
s

t
h
e

t
o
o
l
s

-

*
*
g
u
a
r
d
i
a
n
*
*

-

D
e
c
i
d
e
s

w
h
e
n

h
u
m
a
n

r
e
v
i
e
w

i
s

n
e
e
d
e
d

(
r
i
s
k

x

c
o
m
p
l
e
x
i
t
y

x

c
o
n
f
i
d
e
n
c
e
)

-

*
*
c
u
r
a
t
o
r
*
*

-

D
e
r
i
v
e
s

d
o
c

a
n
d

p
a
t
t
e
r
n

a
c
t
i
o
n
s

f
r
o
m

c
h
a
n
g
e
d

f
i
l
e
s

-

*
*
r
o
u
t
e
r
_
a
g
e
n
t
*
*

-

R
o
u
t
e
s

t
a
s
k
s

a
n
d

a
d
v
i
s
e
s

o
n

m
o
d
e
l
/
a
g
e
n
t

c
h
o
i
c
e

-

*
*
o
r
c
h
e
s
t
r
a
t
o
r
*
*

-

P
l
a
n
s

w
o
r
k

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

a
n
d

c
o
o
r
d
i
n
a
t
e
s

t
h
e

o
t
h
e
r

a
g
e
n
t
s
'

r
u
n
s

#
#
#

E
x
e
c
u
t
i
o
n

E
n
g
i
n
e

T
h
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

p
i
e
c
e
s

a

t
u
r
n

i
s

b
u
i
l
t

f
r
o
m
.

-

*
*
H
a
r
n
e
s
s

E
n
g
i
n
e
*
*
:

C
o
r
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

e
n
g
i
n
e

m
a
n
a
g
i
n
g

a
g
e
n
t

w
o
r
k
f
l
o
w
s

-

*
*
T
o
o
l

C
a
t
a
l
o
g
*
*
:

C
o
l
l
e
c
t
i
o
n

o
f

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
o
o
l
s

a
n
d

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

-

*
*
C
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

M
a
n
a
g
e
r
*
*
:

H
a
n
d
l
e
s

p
r
o
v
i
d
e
r

a
n
d

s
y
s
t
e
m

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

-

*
*
M
e
m
o
r
y

E
n
g
i
n
e
*
*
:

M
a
n
a
g
e
s

l
o
n
g
-
t
e
r
m

m
e
m
o
r
y

a
n
d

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

-

*
*
P
l
u
g
i
n

L
o
a
d
e
r
*
*
:

R
u
n
t
i
m
e

p
l
u
g
i
n

d
i
s
c
o
v
e
r
y

a
n
d

l
o
a
d
i
n
g

#
#
#

A
g
e
n
t

a
n
d

M
o
d
e
l

S
e
l
e
c
t
i
o
n

T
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

i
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

p
e
r

p
r
o
j
e
c
t

i
n

`
~
/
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
p
r
o
j
e
c
t
s
/
<
p
r
o
j
e
c
t
-
i
d
>
/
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
j
s
o
n
`
.

T
h
e

f
i
l
e

h
o
l
d
s

t
w
o

h
a
l
v
e
s
:

`
a
g
e
n
t
s
`

m
a
p
s

a
n

a
g
e
n
t

i
d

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

i
t

r
u
n
s

o
n
,

a
n
d

`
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
`

n
a
m
e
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
h
e

s
u
r
f
a
c
e

c
u
r
r
e
n
t
l
y

r
u
n
s

a
s
.

O
n
e

w
r
i
t
e
r

k
e
e
p
s

b
o
t
h
,

b
e
c
a
u
s
e

a

w
r
i
t
e
r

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

h
a
l
f

a
l
o
n
e

s
i
l
e
n
t
l
y

d
r
o
p
p
e
d

t
h
e

o
t
h
e
r
.

A
n

A
B
S
E
N
T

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

t
i
e
r

d
e
f
a
u
l
t
;

a
n

e
m
p
t
y

v
a
l
u
e

i
s

n
e
v
e
r

s
t
o
r
e
d
,

s
o

"
n
o

c
h
o
i
c
e
"

i
s

a

m
i
s
s
i
n
g

r
o
w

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

b
l
a
n
k
.

A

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
h
o
i
c
e

s
h
a
d
o
w
s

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

f
i
l
e

f
r
o
m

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
.

[
[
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
/
u
i
/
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
p
y
#
_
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
]
]

w
r
i
t
e
s

b
o
t
h

h
a
l
v
e
s

i
n

o
n
e

a
t
o
m
i
c

r
e
p
l
a
c
e
,

s
o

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
w
r
i
t
e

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

h
a
l
f

a

c
h
o
i
c
e
.

#
#
#

P
e
e
r

s
e
s
s
i
o
n
s

E
a
c
h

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

i
s

a

f
i
r
s
t
-
c
l
a
s
s

s
e
s
s
i
o
n
:

i
t
s

t
u
r
n
s

a
r
e

r
e
c
o
r
d
e
d

u
n
d
e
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

i
d

b
y

[
[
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
/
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
/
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
.
p
y
#
P
e
e
r
S
e
s
s
i
o
n
R
e
c
o
r
d
]
]
.

[
[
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
/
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
/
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
.
p
y
#
s
n
a
p
s
h
o
t
_
b
a
c
k
f
i
l
l
]
]

r
e
c
o
v
e
r
s

t
h
e

t
u
r
n
s

f
r
o
m

t
h
e

s
t
e
p
-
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

s
n
a
p
s
h
o
t
s

f
o
r

a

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

p
r
e
d
a
t
e
s

t
h
e

p
e
e
r

w
r
i
t
i
n
g

i
t
s

o
w
n

s
e
s
s
i
o
n

(
o
r

t
h
a
t

n
e
v
e
r

g
o
t

w
r
i
t
t
e
n
,

e
.
g
.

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

b
e
f
o
r
e

c
o
m
p
l
e
t
i
n
g
)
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

i
s

m
i
d
-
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

r
e
f
u
s
e
s

n
e
w

t
u
r
n
s

(
4
0
9
)
:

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

b
e
l
o
n
g
s

t
o

t
h
e

r
u
n

t
h
a
t

i
s

h
o
l
d
i
n
g

i
t
,

a
n
d

a

n
e
w

t
u
r
n

w
o
u
l
d

r
a
c
e

i
t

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
;

a

u
s
e
r

w
h
o

o
p
e
n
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

a
n
y
w
a
y

s
e
e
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

g
r
o
w

v
i
a

t
h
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

T
h
e

s
i
d
e
b
a
r

m
a
r
k
s

l
i
v
e

s
e
s
s
i
o
n
s

f
r
o
m

[
[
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
/
u
i
/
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
/
c
h
a
t
.
p
y
#
r
e
g
i
s
t
e
r
_
c
h
a
t
_
r
o
u
t
e
s
]
]
,

a
n

S
S
E

p
u
s
h

o
f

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

—

n
o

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

p
o
l
l
i
n
g
.

#
#
#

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

m
o
d
e
l

i
d
e
n
t
i
t
y

f
o
r

c
o
s
t

t
r
a
c
k
i
n
g

P
r
i
c
e

l
o
o
k
u
p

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
f
i
g
u
r
e
d

p
r
o
v
i
d
e
r

a
n
d

m
o
d
e
l
,

n
e
v
e
r

t
h
e

c
a
n
o
n
i
c
a
l

w
i
r
e

n
a
m
e
.

[
[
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
/
p
r
o
v
i
d
e
r
s
/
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
#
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
]
]

a
c
c
e
p
t
s

b
o
t
h

b
a
r
e

d
e
c
l
a
r
e
d

i
d
s

a
n
d

c
o
n
f
i
g
-
q
u
a
l
i
f
i
e
d

`
p
r
o
v
i
d
e
r
:
m
o
d
e
l
`

i
d
s
:

a

b
a
r
e

m
a
t
c
h

w
i
n
s
,

t
h
e
n

t
h
e

f
i
r
s
t

c
o
l
o
n

s
e
p
a
r
a
t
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

o
n
l
y

w
h
e
n

t
h
a
t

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

a
n
d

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
e

r
e
m
a
i
n
d
e
r

e
x
a
c
t
l
y
.

T
h
e

c
h
o
s
e
n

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

s
u
p
p
l
i
e
s

e
n
d
p
o
i
n
t
,

p
r
i
c
e
s

a
n
d

l
i
m
i
t
s
,

a
n
d

[
[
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
/
p
r
o
v
i
d
e
r
s
/
p
r
i
c
i
n
g
.
p
y
#
M
o
d
e
l
I
d
e
n
t
i
t
y
]
]

i
s

c
a
r
r
i
e
d

o
n

e
a
c
h

m
o
d
e
l

i
n
s
t
a
n
c
e

b
y

[
[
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
/
p
r
o
v
i
d
e
r
s
/
m
o
d
e
l
s
.
p
y
#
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
_
i
n
s
t
a
n
c
e
]
]

w
i
t
h
o
u
t

c
h
a
n
g
i
n
g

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

o
r

c
l
i
e
n
t
.

[
[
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
/
p
r
o
v
i
d
e
r
s
/
p
r
i
c
i
n
g
.
p
y
#
B
e
r
g
C
o
s
t
T
r
a
c
k
i
n
g
]
]

r
e
p
l
a
c
e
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
'
s

d
e
f
a
u
l
t

c
o
s
t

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

o
n

t
h
e

d
e
e
p

a
g
e
n
t
:

m
a
n
u
a
l

`
i
n
p
u
t
_
p
r
i
c
e
`

/

`
o
u
t
p
u
t
_
p
r
i
c
e
`

f
r
o
m

t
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

m
o
d
e
l

o
p
t
i
o
n
s

a
r
e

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
,

i
n

U
S
D

p
e
r

t
o
k
e
n

(
z
e
r
o

i
n
c
l
u
d
e
d
)
,

o
t
h
e
r
w
i
s
e

g
e
n
a
i
-
p
r
i
c
e
s

i
s

q
u
e
r
i
e
d

b
y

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

p
r
o
v
i
d
e
r
,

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

U
R
L
,

t
h
e
n

m
o
d
e
l

i
d
,

a
n
d

a
n

u
n
k
n
o
w
n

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

a

w
a
r
n
i
n
g

a
n
d

n
o

i
n
v
e
n
t
e
d

c
o
s
t
.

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

c
o
s
t

i
s

n
o
t

y
e
t

s
u
r
f
a
c
e
d
:

n
o
t
h
i
n
g

r
e
g
i
s
t
e
r
s

t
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
y
'
s

`
o
n
_
c
o
s
t
_
u
p
d
a
t
e
`

a
n
d

n
o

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
.
u
s
a
g
e
.
c
o
s
t
`

i
s

w
r
i
t
t
e
n
,

s
o

t
h
e

n
u
m
b
e
r

e
x
i
s
t
s

o
n
l
y

i
n
s
i
d
e

t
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
y

—

a

k
n
o
w
n

g
a
p
.

`
G
E
T

/
a
p
i
/
s
e
s
s
i
o
n
s
/
{
i
d
}
`

r
e
p
o
r
t
s

[
[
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
/
u
i
/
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
/
s
e
s
s
i
o
n
s
.
p
y
#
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
_
s
t
a
t
u
s
]
]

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

o
l
d

m
a
r
k
e
r
:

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

s
i
z
e

v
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

m
e
s
s
a
g
e

c
o
u
n
t
,

w
i
t
h

n
o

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

c
o
v
e
r
e
d

p
r
e
f
i
x
.

#
#
#

S
e
s
s
i
o
n

h
i
s
t
o
r
y
:

t
w
o

t
r
a
c
k
s

A

s
e
s
s
i
o
n

k
e
e
p
s

a
n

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

r
e
c
o
r
d

a
n
d

a

d
e
r
i
v
e
d

m
o
d
e
l
-
f
a
c
i
n
g

v
i
e
w
,

s
o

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

s
h
r
i
n
k
s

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

s
e
e
s

w
i
t
h
o
u
t

r
e
w
r
i
t
i
n
g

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
.

[
[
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
/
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
/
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
.
p
y
]
]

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
e

v
i
e
w

—

t
h
e

p
a
s
s
'
s

`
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
`
,

i
.
e
.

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

—

i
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
'
s

m
e
t
a
d
a
t
a

u
n
d
e
r

`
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
`
;

`
l
o
a
d
`

d
i
s
c
a
r
d
s

a

c
o
r
r
u
p
t

v
a
l
u
e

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
.

[
[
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
/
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
/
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
p
y
#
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
#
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
]
]

w
r
i
t
e
s

i
t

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

r
e
c
o
r
d
'
s

C
A
S

p
a
t
h
,

a
n
d

[
[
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
/
u
i
/
l
i
v
e
_
r
u
n
.
p
y
#
L
i
v
e
R
u
n
#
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
]
]

h
a
n
d
s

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
t

p
a
s
s

s
t
a
r
t

w
h
i
l
e

p
i
n
n
i
n
g

t
h
e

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

o
r
i
g
i
n
a
l
s

a
s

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
.

[
[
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
/
u
i
/
l
i
v
e
_
r
u
n
.
p
y
#
L
i
v
e
R
u
n
#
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
]
]

a
p
p
e
n
d
s

o
n
l
y

g
e
n
u
i
n
e
l
y

n
e
w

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
n
d

s
a
v
e
s

t
h
e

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

i
n
c
l
u
d
i
n
g

o
n
e

t
h
a
t

d
i
d

n
o
t

c
o
m
p
a
c
t
.

T
h
e

v
i
e
w

i
s

c
o
m
p
l
e
t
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

n
o
t

a

d
i
f
f

o
r

h
a
s
h

o
f

a

c
o
v
e
r
e
d

p
r
e
f
i
x
;

n
o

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

a
r
t
i
f
a
c
t

i
s

e
v
e
r

a

s
o
u
r
c
e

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
.

#
#
#

D
u
r
a
b
l
e

T
u
r
n

H
o
s
t

O
n
e

t
u
r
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

h
e
l
d

b
y

[
[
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
/
u
i
/
l
i
v
e
_
r
u
n
.
p
y
#
L
i
v
e
R
u
n
]
]

—

t
h
e
r
e

i
s

n
o

e
x
t
e
r
n
a
l

d
u
r
a
b
l
e

e
n
g
i
n
e
.

T
h
e

t
u
r
n

a
g
e
n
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

[
[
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
/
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
/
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
y
#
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
]
]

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

a

`
P
o
s
t
g
r
e
s
S
t
e
p
S
t
o
r
e
`

o
b
s
e
r
v
e
r
,

a
n
d

e
v
e
r
y

p
a
s
s

p
e
r
s
i
s
t
s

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

t
h
r
o
u
g
h

[
[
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
/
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
/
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
p
y
#
g
e
t
_
s
t
o
r
e
]
]
.

A

g
a
t
e
d

t
o
o
l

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
,

a
n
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

a
n
d

a
s
k
_
u
s
e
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

a
r
e

o
n
l
y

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

b
y

t
h
e

u
s
e
r
.

[
[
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
/
u
i
/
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
/
c
h
a
t
.
p
y
#
r
e
g
i
s
t
e
r
_
c
h
a
t
_
r
o
u
t
e
s
]
]

r
o
u
t
e
s

s
t
a
r
t
,

s
t
e
e
r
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
o
p

a
n
d

s
t
a
t
u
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
a
t

l
i
v
e

r
u
n
:

`
P
O
S
T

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
r
e
a
m
`

s
t
a
r
t
s

a

f
r
e
s
h

t
u
r
n
,

s
t
e
e
r
s

a

l
i
v
e

o
n
e
,

o
r

r
e
s
u
m
e
s

a

p
a
r
k
e
d

o
n
e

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

a
n
d

[
[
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
/
u
i
/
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
/
c
h
a
t
.
p
y
#
_
w
i
t
h
_
h
e
a
r
t
b
e
a
t
]
]

w
r
a
p
s

t
h
e

S
S
E

f
e
e
d

s
o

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

k
e
e
p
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

w
a
r
m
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

s
u
r
v
i
v
e
s

a

b
a
c
k
e
n
d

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

[
[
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
/
u
i
/
l
i
v
e
_
r
u
n
.
p
y
#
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
]
]

a
n
s
w
e
r
s

`
G
E
T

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

w
i
t
h

t
h
e

r
e
c
o
r
d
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

—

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
s

a

l
i
v
e

r
u
n
'
s

`
p
e
n
d
i
n
g
`

—

w
h
e
n

n
o

l
i
v
e

r
u
n

e
x
i
s
t
s
.

T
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
s
t
o
r
e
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

f
r
o
m

t
h
a
t

s
t
a
t
u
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

r
e
a
c
h
e
s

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

`
P
O
S
T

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
r
e
a
m
`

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

a

l
i
v
e

p
a
r
k

u
s
e
s
.

S
t
o
p
p
i
n
g

s
u
c
h

a

r
u
n

i
s

[
[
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
/
u
i
/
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
/
c
h
a
t
.
p
y
#
_
s
t
o
p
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
_
r
u
n
]
]
:

t
h
e

s
a
m
e

`
s
t
o
p
p
e
d
`

f
l
a
g

s
e
r
v
e
s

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

a
n
d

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

o
n
e
,

w
h
i
c
h

c
l
e
a
r
s

t
h
e

r
e
c
o
r
d
'
s

p
a
r
k

a
n
d

r
e
c
o
r
d
s

a

`
s
t
o
p
`

m
a
r
k
e
r

o
n

t
h
e

m
e
t
a
d
a
t
a

(
[
[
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
/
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
/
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
p
y
#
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
#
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
]
]
)
;

[
[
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
/
u
i
/
l
i
v
e
_
r
u
n
.
p
y
#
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
]
]

r
e
a
d
s

t
h
e

m
a
r
k
e
r

s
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

t
u
r
n
'
s

s
a
v
e

d
r
o
p
s

t
h
e

m
a
r
k
e
r

a
g
a
i
n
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

—

[
[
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
/
u
i
/
l
i
v
e
_
r
u
n
.
p
y
#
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
]
]

i
n
s
t
e
a
d

s
u
r
f
a
c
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

o
w
n

c
a
l
l
s

f
r
o
m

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

a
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
,

[
[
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
/
u
i
/
l
i
v
e
_
r
u
n
.
p
y
#
L
i
v
e
R
u
n
#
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
]
]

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

p
e
e
r

f
r
o
m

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

o
u
t
p
u
t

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

p
a
r
e
n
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

s
o

a
p
p
r
o
v
i
n
g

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

[
[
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
/
u
i
/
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
/
c
h
a
t
.
p
y
#
_
n
o
r
m
a
l
i
s
e
_
t
o
o
l
_
p
a
r
t
s
]
]

d
r
o
p
s

t
h
e

u
n
d
e
c
l
a
r
e
d

`
t
o
o
l
N
a
m
e
`

a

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

`
t
o
o
l
-
<
n
a
m
e
>
`

p
a
r
t

m
a
y

c
a
r
r
y
,

w
i
t
h
o
u
t

w
h
i
c
h

t
h
e

w
h
o
l
e

r
e
s
u
m
e

b
o
d
y

f
a
i
l
e
d

t
o

p
a
r
s
e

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

w
a
s

l
o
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
a
b
l
e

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

r
i
d
e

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

(
s
t
a
m
p
e
d

a
t

e
v
e
r
y

p
a
s
s

e
n
d
)
,

a
n

a
d
-
h
o
c

p
e
e
r
'
s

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

(
n
a
m
e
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
s
,

m
o
d
e
l
)

r
i
d
e
s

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
,

a
n
d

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

s
c
a
n

r
e
c
o
v
e
r
s

p
a
r
k
s

f
r
o
m

r
e
c
o
r
d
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

s
t
a
m
p

e
x
i
s
t
e
d
.

O
n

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
,

p
e
e
r
s

a
r
e

p
a
i
r
e
d

w
i
t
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
'
s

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
s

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

a
r
g
u
m
e
n
t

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

(
[
[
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
/
u
i
/
l
i
v
e
_
r
u
n
.
p
y
#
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
]
]
)
;

a

p
e
e
r

r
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

i
t
s

r
e
c
o
r
d

r
e
s
u
m
e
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
,

a
n
d

i
t
s

o
u
t
p
u
t

r
e
t
u
r
n
s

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
,

n
e
v
e
r

a
s

a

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
e

c
r
a
s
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

r
e
c
o
r
d
e
d

f
i
n
a
l

t
e
x
t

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

w
i
t
h
o
u
t

a

p
r
o
m
p
t

—

a
t

b
o
o
t

a

s
w
e
e
p

(
[
[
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
/
u
i
/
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
/
c
h
a
t
.
p
y
#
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
]
]
)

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

f
o
r

p
a
r
e
n
t
s

t
h
a
t

d
i
e
d

p
a
r
k
e
d
.

C
o
n
c
u
r
r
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

f
o
r

o
n
e

p
a
r
k

s
h
a
r
e

a

s
i
n
g
l
e

r
e
s
u
m
e

(
[
[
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
/
u
i
/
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
/
c
h
a
t
.
p
y
#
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
_
t
u
r
n
]
]
)
,

s
o

a

r
e
-
s
e
n
t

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
n
n
o
t

s
p
a
w
n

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

t
w
i
c
e
;

s
t
o
p
p
i
n
g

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

c
l
e
a
r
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

p
a
r
k

a
n
d

e
v
e
r
y

p
e
e
r

p
a
r
k

u
n
d
e
r

i
t
,

a
n
d

t
h
e

s
t
o
p

m
a
r
k
e
r

r
i
d
e
s

t
h
e

r
e
c
o
r
d

u
n
t
i
l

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
'
s

s
a
v
e

c
l
e
a
r
s

i
t
.

C
o
n
s
o
l
e

t
o
o
l
s

c
o
m
e

f
r
o
m

[
[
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
/
a
g
e
n
t
s
/
c
o
n
s
o
l
e
_
g
a
t
e
.
p
y
#
B
e
r
g
C
o
n
s
o
l
e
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
]
]

f
o
r

e
v
e
r
y

a
g
e
n
t
,

n
o
t

t
h
e

d
e
e
p

a
g
e
n
t
'
s

b
u
i
l
t
-
i
n

c
o
n
s
o
l
e

a
n
d

n
o
t

a

b
e
r
g

f
i
l
e
-
t
o
o
l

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
d
e
l
e
t
e
d
)
.

S
h
e
l
l
-
s
p
a
w
n
i
n
g

p
r
o
f
i
l
e
s

a
l
s
o

g
e
t

t
h
e

d
e
e
p

a
g
e
n
t
'
s

m
o
n
i
t
o
r

t
o
o
l
s
:

[
[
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
/
a
g
e
n
t
s
/
c
o
n
s
o
l
e
_
g
a
t
e
.
p
y
#
B
e
r
g
C
o
n
s
o
l
e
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
#
b
e
f
o
r
e
_
t
o
o
l
_
e
x
e
c
u
t
e
]
]

g
o
v
e
r
n
s

`
s
t
a
r
t
_
m
o
n
i
t
o
r
`
'
s

c
o
m
m
a
n
d

u
n
d
e
r

t
h
e

s
a
m
e

c
o
m
p
i
l
e
d

r
u
l
e
s
e
t

(
d
e
n
y

r
e
f
u
s
e
s

b
e
f
o
r
e

s
p
a
w
n
,

a
s
k

p
a
r
k
s

o
n

t
h
e

c
a
r
d
)
,

a
n
d

m
o
n
i
t
o
r

e
v
e
n
t
s

s
t
e
e
r

i
n
t
o

t
h
e

r
u
n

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

o
n
e

s
h
a
r
e
d

q
u
e
u
e

(
[
[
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
/
a
g
e
n
t
s
/
m
o
n
i
t
o
r
_
q
u
e
u
e
.
p
y
#
s
h
a
r
e
d
_
m
e
s
s
a
g
e
_
q
u
e
u
e
]
]
)

t
h
a
t

b
o
t
h

t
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
'
s

d
r
a
i
n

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
n
d

t
h
e

t
u
r
n
'
s

d
e
p
s

c
a
r
r
y
.

T
h
e

o
n
e

p
e
r
m
i
s
s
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

t
h
e

r
u
l
e
s
e
t

[
[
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
/
c
o
n
f
i
g
/
p
e
r
m
i
s
s
i
o
n
s
.
p
y
#
c
o
m
p
i
l
e
_
r
u
l
e
s
e
t
]
]

c
o
m
p
i
l
e
s

f
r
o
m

t
h
e

`
p
e
r
m
i
s
s
i
o
n
s
`

b
l
o
c
k

(
d
e
n
y
,

t
h
e
n

a
s
k
,

t
h
e
n

a
l
l
o
w

c
o
m
m
a
n
d

r
u
l
e
s
;

a
u
t
o

a
s
k
s

b
e
f
o
r
e

m
u
t
a
t
i
n
g
,

`
f
u
l
l
`

a
l
l
o
w
s
,

r
e
a
d
-
o
n
l
y

d
e
n
i
e
s

a
n
d

h
i
d
e
s
)
:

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

g
u
a
r
d

r
e
f
u
s
e
s

d
e
n
i
e
d

p
a
t
h
s

a
n
d

c
o
m
m
a
n
d
s

i
n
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
s

w
i
t
h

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

t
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
y
'
s

h
o
o
k

p
a
r
k
s

a
n

"
a
s
k
"

v
e
r
d
i
c
t

o
n

t
h
e

s
a
m
e

d
u
r
a
b
l
e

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

(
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
'
s

a
s
k

c
a
l
l
b
a
c
k

c
a
n
n
o
t

c
o
m
p
l
e
t
e

a
n

e
x
e
c
u
t
i
o
n

—

i
t
s

t
o
o
l

g
u
a
r
d

i
s

s
y
n
c
h
r
o
n
o
u
s

a
n
d

r
e
f
u
s
e
s

e
v
e
r
y

a
s
k

v
e
r
d
i
c
t
,

s
o

t
h
e

g
u
a
r
d

r
u
n
s

a
n

a
s
k
-
t
o
-
a
l
l
o
w

p
r
o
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

s
a
m
e

p
o
l
i
c
y
)
.

T
h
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
e
r
'
s

w
r
i
t
e

l
e
d
g
e
r

i
s

[
[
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
/
a
g
e
n
t
s
/
c
o
n
s
o
l
e
_
g
a
t
e
.
p
y
#
C
h
a
n
g
e
L
e
d
g
e
r
]
]
,

r
e
c
o
r
d
i
n
g

s
u
c
c
e
s
s
f
u
l

w
r
i
t
e
s

a
n
d

e
d
i
t
s

i
n
t
o

`
d
e
p
s
.
c
h
a
n
g
e
s
`

f
r
o
m

t
h
e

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
e
m
s
e
l
v
e
s
.

R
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
s

r
e
l
e
a
s
e

o
n

a
n
y

e
x
p
l
i
c
i
t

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

o
n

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

a
n
d

o
n

a
n
y

f
r
e
s
h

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
:

[
[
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
/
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
/
r
u
n
a
w
a
y
_
g
u
a
r
d
.
p
y
#
R
u
n
a
w
a
y
G
u
a
r
d
#
b
e
f
o
r
e
_
t
o
o
l
_
e
x
e
c
u
t
e
]
]

r
e
s
e
t
s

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

w
h
e
n

t
h
e

f
r
a
m
e
w
o
r
k

m
a
r
k
s

t
h
e

c
a
l
l

a
p
p
r
o
v
e
d
,

a
n
d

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

r
e
s
e
t
s

i
t

o
n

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

a
n
d

s
t
a
r
t
,

s
o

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

n
e
v
e
r

r
e
-
p
a
r
k
s

o
n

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
.

G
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
s

c
a
r
r
y

t
h
e
i
r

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

i
n

p
e
n
d
i
n
g

p
a
y
l
o
a
d
s
,

a
n
d

a

d
u
r
a
b
l
e

a
n
s
w
e
r

n
a
m
i
n
g

t
h
e
m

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

t
u
r
n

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
.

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

e
n
c
o
d
e
r

(
[
[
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
/
u
i
/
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
s
t
r
e
a
m
.
p
y
#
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
V
e
r
c
e
l
A
I
E
v
e
n
t
S
t
r
e
a
m
]
]
)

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
s

a

t
e
x
t

o
r

r
e
a
s
o
n
i
n
g

s
t
a
r
t

f
o
r

a
n
y

d
e
l
t
a

w
h
o
s
e

s
t
a
r
t

t
h
a
t

e
n
c
o
d
e
r

i
n
s
t
a
n
c
e

n
e
v
e
r

e
m
i
t
t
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

j
o
i
n
i
n
g

m
i
d
-
p
a
r
t

n
e
v
e
r

r
e
c
e
i
v
e
s

d
e
l
t
a
-
w
i
t
h
o
u
t
-
s
t
a
r
t
.

#
#

2
.

I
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

D
e
t
a
i
l
s

T
h
e

m
o
d
u
l
e
s
,

s
t
o
r
a
g
e

a
n
d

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

t
h
e

s
y
s
t
e
m

i
s

b
u
i
l
t

o
n
.

#
#
#

C
o
r
e

M
o
d
u
l
e
s

T
h
e

m
o
d
u
l
e
s

e
v
e
r
y

t
u
r
n

p
a
t
h

r
u
n
s

t
h
r
o
u
g
h
.

-

*
*
`
c
o
r
e
/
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
.
p
y
`
*
*
:

S
h
a
r
e
d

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
m
e
n
t

w
i
t
h

p
e
r
s
i
s
t
e
n
t

s
t
o
r
a
g
e

-

*
*
`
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
/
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
y
`
*
*
:

T
h
e

`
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

a
n
d

i
t
s

`
P
o
s
t
g
r
e
s
S
t
e
p
S
t
o
r
e
`

-

*
*
`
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
/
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
p
y
`
*
*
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

s
t
o
r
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

a
n
d

s
e
l
e
c
t
i
o
n

-

*
*
`
u
i
/
l
i
v
e
_
r
u
n
.
p
y
`
*
*
:

T
h
e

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

l
i
v
e

r
u
n
:

o
n
e

t
u
r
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

p
a
r
k
e
d

o
n

u
s
e
r

g
a
t
e
s

-

*
*
`
a
g
e
n
t
s
/
b
u
i
l
d
.
p
y
`
*
*
:

T
h
e

o
n
e

a
g
e
n
t

a
s
s
e
m
b
l
y

e
v
e
r
y

r
o
s
t
e
r

a
g
e
n
t

b
u
i
l
d
s

t
h
r
o
u
g
h

-

*
*
`
c
o
n
f
i
g
/
p
a
t
h
s
.
p
y
`
*
*
:

T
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

a

l
o
c
a
t
i
o
n

i
s

a
n
s
w
e
r
e
d

—

`
r
e
s
o
l
v
e
_
c
o
n
f
i
g
_
d
i
r
`
,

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
a
t
a
_
d
i
r
`

a
n
d

`
p
r
o
j
e
c
t
_
i
d
_
f
o
r
`
.

N
o

m
o
d
u
l
e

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

a

p
a
t
h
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

d
i
r
e
c
t
o
r
y

i
s

n
e
v
e
r

c
o
n
s
u
l
t
e
d

-

*
*
`
c
o
n
f
i
g
/
p
e
r
m
i
s
s
i
o
n
s
.
p
y
`
*
*
:

T
h
e

o
n
e

p
e
r
m
i
s
s
i
o
n

e
n
g
i
n
e

—

t
h
e

`
p
e
r
m
i
s
s
i
o
n
s
`

b
l
o
c
k

a
s

a

c
o
m
p
i
l
e
d

`
P
e
r
m
i
s
s
i
o
n
R
u
l
e
s
e
t
`
,

p
l
u
s

`
g
u
a
r
d
_
p
r
o
j
e
c
t
i
o
n
`
'
s

a
s
k
-
t
o
-
a
l
l
o
w

v
i
e
w

f
o
r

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

s
y
n
c
h
r
o
n
o
u
s

g
u
a
r
d

-

*
*
`
p
l
a
n
s
/
s
t
o
r
e
.
p
y
`
*
*
:

T
h
e

p
l
a
n

s
t
o
r
e

a
t

P
R
O
J
E
C
T

s
c
o
p
e

—

t
h
e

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

p
r
o
j
e
c
t
'
s

p
l
a
n

l
i
v
e
s

i
n

v
i
a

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
a
t
a
_
d
i
r
`
,

a
n
d

`
t
o
d
o
_
p
a
t
h
`

b
o
u
n
d

a
w
a
y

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

-

*
*
`
p
l
a
n
s
/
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
.
p
y
`
*
*
:

T
h
e

p
l
a
n

t
o
o
l
s

a
s

a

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

w
i
t
h

t
h
e

`
p
l
a
n
_
t
o
o
l
s
`

t
o
o
l
s
e
t

i
d
,

p
l
u
s

t
h
e

`
f
r
o
m
_
s
p
e
c
`

t
h
a
t

l
e
t
s

a

s
p
e
c

f
i
l
e

n
a
m
e

i
t

-

*
*
`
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
/
s
p
e
c
_
e
x
p
o
r
t
.
p
y
`
*
*
:

W
a
l
k
s

a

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

a
n
d

w
r
i
t
e
s

t
h
r
e
e
-
f
o
r
m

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

e
n
t
r
i
e
s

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
a
l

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

s
o

a
n

e
x
p
o
r
t
e
d

s
p
e
c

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

a
g
e
n
t

-

*
*
`
p
l
a
n
s
/
t
o
o
l
s
.
p
y
`
*
*
:

T
h
e

p
l
a
n

t
o
o
l
s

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
,

o
v
e
r

M
a
r
k
d
o
w
n

f
i
l
e
s

t
h
e

u
s
e
r

e
d
i
t
s

b
y

h
a
n
d

-

*
*
`
u
i
/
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
/
p
l
a
n
s
.
p
y
`
*
*
:

`
/
a
p
i
/
p
l
a
n
s
/
t
o
o
l
s
/
{
t
o
o
l
}
`

—

t
h
e

p
a
n
e
l
'
s

d
a
t
a

p
a
t
h
,

r
e
s
o
l
v
i
n
g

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
j
e
c
t
-
s
c
o
p
e
d

t
o
o
l
s

a

t
u
r
n

c
a
r
r
i
e
s

#
#
#

D
a
t
a

S
t
o
r
a
g
e

W
h
e
r
e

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

d
a
t
a

i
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

-

*
*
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
*
*
:

P
o
s
t
g
r
e
s

—

s
e
s
s
i
o
n
s

a
r
e

g
l
o
b
a
l
;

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

s
e
r
v
e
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
s
,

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

a
n
d

s
t
e
p
s

-

*
*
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
*
*
:

S
n
a
p
s
h
o
t
s
,

a

s
t
e
p
-
e
v
e
n
t

t
r
a
i
l

a
n
d

a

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

p
o
o
l

-

*
*
C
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

T
r
a
f
f
i
c
*
*
:

P
o
s
t
g
r
e
s

—

o
n
e

r
o
w

p
e
r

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

p
e
e
r

b
u
s

d
e
l
i
v
e
r
s
,

b
y

`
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
/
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
y
`

o
v
e
r

t
h
e

s
h
a
r
e
d

p
o
o
l
,

`
p
r
o
j
e
c
t
_
i
d
`
-
s
c
o
p
e
d

s
o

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

s
e
r
v
e
s

m
a
n
y

p
r
o
j
e
c
t
s
.

D
e
l
i
v
e
r
y

i
t
s
e
l
f

i
s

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
:

[
[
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
/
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
/
b
u
s
.
p
y
#
B
e
r
g
M
e
s
s
a
g
e
B
u
s
]
]

i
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
'
s

o
w
n

`
I
n
M
e
m
o
r
y
M
e
s
s
a
g
e
B
u
s
`

w
i
t
h

o
n
e

o
v
e
r
r
i
d
e
,

n
e
v
e
r

a

r
e
-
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

-

*
*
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

C
h
e
c
k
p
o
i
n
t
s
*
*
:

P
o
s
t
g
r
e
s

—

`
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
/
c
h
e
c
k
p
o
i
n
t
s
.
p
y
`

i
m
p
l
e
m
e
n
t
s

p
y
d
a
n
t
i
c
-
d
e
e
p
'
s

`
C
h
e
c
k
p
o
i
n
t
S
t
o
r
e
`

P
r
o
t
o
c
o
l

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

p
o
o
l
,

m
e
s
s
a
g
e
s

s
e
r
i
a
l
i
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

o
w
n

`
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
`
.

O
f
f

u
n
l
e
s
s

a

`
c
h
e
c
k
p
o
i
n
t
s
`

c
o
n
f
i
g

b
l
o
c
k

a
s
k
s

f
o
r

i
t

-

*
*
T
r
a
n
s
c
r
i
p
t

S
t
o
r
a
g
e
*
*
:

J
S
O
N
L

f
i
l
e
s

f
o
r

a
u
t
o
s
a
v
e
d

s
e
s
s
i
o
n

h
i
s
t
o
r
y

—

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

a
n
d

m
a
n
a
g
e
s

t
h
e
s
e

b
y

h
a
n
d

-

*
*
P
l
a
n

S
t
o
r
e
*
*
:

M
a
r
k
d
o
w
n

f
i
l
e
s

u
n
d
e
r

`
~
/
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
p
r
o
j
e
c
t
s
/
<
p
r
o
j
e
c
t
-
i
d
>
/
t
o
d
o
s
/
`
,

w
r
i
t
t
e
n

b
y

b
o
t
h

t
h
e

a
g
e
n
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

—

b
e
r
g
'
s

o
w
n

(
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
/
p
l
a
n
s
/
`
)
,

n
o
t

a

p
l
u
g
i
n
'
s
.

W
i
t
h

n
o

p
r
o
j
e
c
t

i
n

p
l
a
y

t
h
e

g
l
o
b
a
l

`
~
/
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
t
o
d
o
s
/
`

i
s

u
s
e
d
,

p
e
r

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
a
t
a
_
d
i
r
`
;

n
e
v
e
r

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

d
i
r
e
c
t
o
r
y

#
#
#

C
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

M
a
n
a
g
e
m
e
n
t

H
o
w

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

i
s

r
e
a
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

-

*
*
P
r
o
v
i
d
e
r

C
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
*
*
:

`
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
b
e
r
g
a
g
e
n
t
s
.
j
s
o
n
c
`

w
i
t
h

p
r
o
v
i
d
e
r
-
s
p
e
c
i
f
i
c

s
e
t
t
i
n
g
s

-

*
*
P
l
u
g
i
n

C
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
*
*
:

`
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
p
l
u
g
i
n
s
/
*
.
y
a
m
l
`

f
o
r

p
l
u
g
i
n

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

-

*
*
R
u
n
t
i
m
e

P
r
o
f
i
l
e
s
*
*
:

`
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
p
r
o
f
i
l
e
s
.
y
a
m
l
`

f
o
r

n
a
m
e
d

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
s

#
#

3
.

T
e
c
h
n
i
c
a
l

C
o
n
s
t
r
a
i
n
t
s

T
h
e

b
o
u
n
d
a
r
i
e
s

a

c
o
n
t
r
i
b
u
t
o
r

a
n
d

t
h
e

r
u
n
t
i
m
e

m
u
s
t

r
e
s
p
e
c
t
.

#
#
#

E
x
e
c
u
t
i
o
n

E
n
v
i
r
o
n
m
e
n
t

T
h
e

e
n
v
i
r
o
n
m
e
n
t

e
v
e
r
y

c
o
m
m
a
n
d

r
u
n
s

i
n
.

-

*
*
N
o
n
-
I
n
t
e
r
a
c
t
i
v
e

S
h
e
l
l
*
*
:

A
l
l

o
p
e
r
a
t
i
o
n
s

r
u
n

i
n

n
o
n
-
i
n
t
e
r
a
c
t
i
v
e

m
o
d
e

-

*
*
N
o

I
n
t
e
r
a
c
t
i
v
e

T
o
o
l
s
*
*
:

B
a
n
n
e
d

t
o
o
l
s

i
n
c
l
u
d
e

`
v
i
m
`
,

`
n
a
n
o
`
,

`
l
e
s
s
`
,

`
m
o
r
e
`
,

`
m
a
n
`

-

*
*
P
r
i
v
i
l
e
g
e
d

O
p
e
r
a
t
i
o
n
s
*
*
:

N
o

`
s
u
d
o
`

c
o
m
m
a
n
d
s
;

a
l
l

o
p
e
r
a
t
i
o
n
s

a
r
e

n
o
n
-
p
r
i
v
i
l
e
g
e
d

-

*
*
S
e
c
u
r
i
t
y

B
o
u
n
d
a
r
i
e
s
*
*
:

A
l
l

o
p
e
r
a
t
i
o
n
s

m
u
s
t

b
e

w
i
t
h
i
n

u
s
e
r
'
s

p
e
r
m
i
s
s
i
o
n
s

#
#
#

S
y
s
t
e
m

I
n
t
e
g
r
a
t
i
o
n

W
h
a
t

a

n
e
w

c
o
m
p
o
n
e
n
t

m
u
s
t

i
n
t
e
g
r
a
t
e

w
i
t
h
.

-

*
*
P
l
u
g
i
n

A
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
*
*
:

M
u
s
t

f
o
l
l
o
w

p
l
u
g
i
n

c
o
n
t
r
a
c
t

f
o
r

p
r
o
p
e
r

i
n
t
e
g
r
a
t
i
o
n

-

*
*
T
o
o
l
i
n
g

I
n
t
e
g
r
a
t
i
o
n
*
*
:

M
u
s
t

i
n
t
e
g
r
a
t
e

w
i
t
h

t
o
o
l

c
a
t
a
l
o
g

a
n
d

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

r
o
u
t
i
n
g

-

*
*
M
e
m
o
r
y

S
y
s
t
e
m
*
*
:

M
u
s
t

i
n
t
e
r
f
a
c
e

w
i
t
h

s
h
a
r
e
d

c
o
n
t
e
x
t

a
n
d

m
e
m
o
r
y

s
y
s
t
e
m
s

-

*
*
R
o
u
t
e
r

I
n
t
e
g
r
a
t
i
o
n
*
*
:

M
u
s
t

w
o
r
k

w
i
t
h

r
o
u
t
e
r

s
t
a
t
i
s
t
i
c
s

a
n
d

r
o
u
t
i
n
g

d
e
c
i
s
i
o
n
s

#
#

4
.

T
e
c
h
n
i
c
a
l

I
n
t
e
r
f
a
c
e

S
t
a
n
d
a
r
d
s

T
h
e

s
h
a
p
e
s

t
h
e

s
y
s
t
e
m
'
s

i
n
t
e
r
f
a
c
e
s

k
e
e
p
.

#
#
#

T
o
o
l

I
n
t
e
r
f
a
c
e

H
o
w

t
o
o
l
s

a
r
e

e
x
p
o
s
e
d

a
n
d

d
i
s
p
a
t
c
h
e
d
.

-

*
*
T
o
o
l

C
a
t
a
l
o
g
*
*
:

S
t
a
n
d
a
r
d
i
z
e
d

t
o
o
l

i
n
t
e
r
f
a
c
e
s

w
i
t
h

r
i
s
k

c
l
a
s
s
i
f
i
c
a
t
i
o
n

-

*
*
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

R
o
u
t
i
n
g
*
*
:

D
y
n
a
m
i
c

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

r
o
u
t
i
n
g

b
a
s
e
d

o
n

e
x
e
c
u
t
i
o
n

c
o
n
t
e
x
t

-

*
*
T
o
o
l

V
a
l
i
d
a
t
i
o
n
*
*
:

V
a
l
i
d
a
t
i
o
n

o
f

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
n
d

p
a
r
a
m
e
t
e
r

s
e
t
s

#
#
#

M
e
m
o
r
y

I
n
t
e
r
f
a
c
e

H
o
w

m
e
m
o
r
y

i
s

r
e
a
d

a
n
d

w
r
i
t
t
e
n
.

-

*
*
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

A
P
I
*
*
:

S
t
a
n
d
a
r
d
i
z
e
d

i
n
t
e
r
f
a
c
e

f
o
r

s
h
a
r
e
d

c
o
n
t
e
x
t

o
p
e
r
a
t
i
o
n
s

-

*
*
M
e
m
o
r
y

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
*
*
:

S
t
a
n
d
a
r
d
i
z
e
d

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

p
a
t
t
e
r
n
s

w
i
t
h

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

-

*
*
M
e
m
o
r
y

A
c
c
e
s
s
*
*
:

R
e
a
d
/
w
r
i
t
e

a
c
c
e
s
s

w
i
t
h

e
x
p
l
i
c
i
t

`
w
h
y
`

f
o
r

c
o
n
t
r
i
b
u
t
i
o
n
s

#
#
#

C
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

I
n
t
e
r
f
a
c
e

H
o
w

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

v
a
l
u
e
s

a
r
e

r
e
s
o
l
v
e
d
.

-

*
*
C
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

S
c
h
e
m
a
*
*
:

S
t
a
n
d
a
r
d
i
z
e
d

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

s
c
h
e
m
a
s

-

*
*
E
n
v
i
r
o
n
m
e
n
t

I
n
t
e
g
r
a
t
i
o
n
*
*
:

I
n
t
e
g
r
a
t
i
o
n

w
i
t
h

e
n
v
i
r
o
n
m
e
n
t

v
a
r
i
a
b
l
e
s

a
n
d

`
.
e
n
v
`

f
i
l
e
s

-

*
*
R
u
n
t
i
m
e

R
e
s
o
l
u
t
i
o
n
*
*
:

R
u
n
t
i
m
e

r
e
s
o
l
u
t
i
o
n

o
f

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

v
a
l
u
e
s

#
#

5
.

T
e
c
h
n
i
c
a
l

I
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

P
a
t
t
e
r
n
s

T
h
e

r
e
c
u
r
r
i
n
g

p
a
t
t
e
r
n
s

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

f
o
l
l
o
w
s
.

#
#
#

E
x
e
c
u
t
i
o
n

P
a
t
t
e
r
n
s

H
o
w

a

r
u
n

i
s

s
t
r
u
c
t
u
r
e
d
.

-

*
*
H
u
m
a
n
-
i
n
-
t
h
e
-
L
o
o
p
*
*
:

E
x
p
l
i
c
i
t

a
p
p
r
o
v
a
l

g
a
t
e
s

f
o
r

a
l
l

m
u
t
a
t
i
n
g

a
c
t
i
o
n
s

-

*
*
S
t
a
t
e

M
a
n
a
g
e
m
e
n
t
*
*
:

C
e
n
t
r
a
l
i
z
e
d

s
t
a
t
e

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

l
i
v
e

r
u
n

(
`
u
i
/
l
i
v
e
_
r
u
n
.
p
y
`
)

-

*
*
E
x
e
c
u
t
i
o
n

F
l
o
w
*
*
:

L
i
n
e
a
r

e
x
e
c
u
t
i
o
n

w
i
t
h

a
p
p
r
o
v
a
l

g
a
t
e
s

#
#
#

M
e
m
o
r
y

P
a
t
t
e
r
n
s

H
o
w

m
e
m
o
r
y

i
s

m
a
n
a
g
e
d

o
v
e
r

t
i
m
e
.

-

*
*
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

P
a
t
t
e
r
n
s
*
*
:

T
i
e
r
e
d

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

a
n
d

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

s
t
r
a
t
e
g
i
e
s

-

*
*
C
o
n
t
e
x
t

M
a
n
a
g
e
m
e
n
t
*
*
:

S
h
a
r
e
d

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
m
e
n
t

w
i
t
h

c
r
o
s
s
-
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
e
n
c
e

-

*
*
M
e
m
o
r
y

O
p
t
i
m
i
z
a
t
i
o
n
*
*
:

A
u
t
o
m
a
t
i
c

m
e
m
o
r
y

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

w
i
t
h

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

#
#
#

P
l
u
g
i
n

P
a
t
t
e
r
n
s

H
o
w

p
l
u
g
i
n
s

p
l
u
g

i
n
.

-

*
*
P
l
u
g
i
n

R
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
*
*
:

S
t
a
n
d
a
r
d
i
z
e
d

p
l
u
g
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

a
n
d

d
i
s
c
o
v
e
r
y

-

*
*
P
l
u
g
i
n

I
n
t
e
g
r
a
t
i
o
n
*
*
:

I
n
t
e
g
r
a
t
i
o
n

w
i
t
h

c
o
r
e

s
y
s
t
e
m
s

t
h
r
o
u
g
h

d
e
f
i
n
e
d

c
o
n
t
r
a
c
t
s

-

*
*
P
l
u
g
i
n

L
i
f
e
c
y
c
l
e
*
*
:

D
e
f
i
n
e
d

p
l
u
g
i
n

l
i
f
e
c
y
c
l
e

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

-

*
*
S
u
r
f
a
c
e
-
o
n
l
y

p
l
u
g
i
n
s
*
*
:

A

p
l
u
g
i
n

m
a
y

s
h
i
p

O
N
L
Y

a

U
I

b
u
n
d
l
e
,

d
e
c
l
a
r
i
n
g

`
u
i
:
`

a
n
d

r
e
g
i
s
t
e
r
i
n
g

n
o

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
.

C
o
r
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

d
o
e
s

n
o
t

l
i
v
e

i
n

a

p
l
u
g
i
n
:

t
h
e

p
l
a
n

s
t
o
r
e

s
i
t
s

i
n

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
/
p
l
a
n
s
/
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

m
a
n
i
f
e
s
t
'
s

r
o
l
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

b
e

a
l
l
o
w
e
d

t
o

w
i
t
h
h
o
l
d

s
o
m
e
t
h
i
n
g

t
h
e

c
o
l
l
a
b
o
r
a
t
i
v
e

l
o
o
p

r
u
n
s

o
n
.

B
e
r
g
'
s

o
w
n

T
o
d
o
s

p
a
n
e
l

i
s

a

n
a
t
i
v
e

s
u
r
f
a
c
e

(
`
a
p
p
/
s
u
r
f
a
c
e
s
/
n
a
t
i
v
e
.
t
s
x
`
)
,

d
e
c
l
a
r
e
d

b
y

`
G
E
T

/
a
p
i
/
p
l
a
n
s
`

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

b
y

a

m
a
n
i
f
e
s
t
.

