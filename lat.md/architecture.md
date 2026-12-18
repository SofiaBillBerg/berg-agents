
#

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

O
v
e
r
v
i
e
w

A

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

o
n

P
y
d
a
n
t
i
c

A
I
:

a

f
r
a
m
e
w
o
r
k
-
a
g
n
o
s
t
i
c

c
o
r
e
,

p
r
o
v
i
d
e
r
-
c
e
n
t
r
i
c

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
,

a
n
d

h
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
l
o
o
p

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
.

#
#

C
o
r
e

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

p
i
e
c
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
:

t
h
e

a
g
e
n
t

r
o
s
t
e
r
,

t
h
e

s
y
s
t
e
m

l
a
y
e
r
s
,

a
n
d

t
h
e

p
a
t
t
e
r
n
s

t
h
e
y

s
h
a
r
e
.

#
#
#

1
.

A
g
e
n
t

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

E
v
e
r
y

a
g
e
n
t

—

b
e
r
g
'
s

r
o
s
t
e
r

a
n
d

a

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

s
p
e
c

f
i
l
e

—

i
s

b
u
i
l
t

t
h
r
o
u
g
h

o
n
e

a
s
s
e
m
b
l
y
.

-

*
*
A
g
e
n
t

r
o
s
t
e
r
*
*

-

`
g
e
n
e
r
a
l
`
,

`
p
l
a
n
n
e
r
`
,

`
g
u
a
r
d
i
a
n
`
,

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
a
t
i
o
n
`
,

`
c
u
r
a
t
o
r
`
,

`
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
`

a
n
d

`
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
`
,

e
a
c
h

b
u
i
l
t

b
y

t
h
e

o
n
e

a
s
s
e
m
b
l
y

i
n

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
b
u
i
l
d
.
p
y
#
b
u
i
l
d
_
a
g
e
n
t
]
]
,

w
h
o
s
e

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

s
i
t
e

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
b
u
i
l
d
.
p
y
#
_
d
e
e
p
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
_
o
n
e
_
p
a
t
h
]
]

o
v
e
r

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
c
r
e
a
t
e
_
d
e
e
p
_
a
g
e
n
t
`
.

A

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

s
p
e
c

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

t
h
e

s
a
m
e

s
i
t
e
:

i
t
s

d
e
c
l
a
r
e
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

b
y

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

(
s
e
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
#
_
s
p
e
c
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
_
i
n
s
t
a
n
c
e
s
]
]
)

a
n
d

i
t
s

d
e
c
l
a
r
e
d

f
i
e
l
d
s

r
i
d
e

t
h
e

s
a
m
e

k
w
a
r
g
s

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
-
c
e
n
t
r
i
c

c
o
n
f
i
g
*
*

-

E
a
c
h

m
o
d
e
l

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

p
r
o
v
i
d
e
r
,

`
b
a
s
e
U
R
L
`
,

`
a
p
i
K
e
y
`
,

`
l
i
m
i
t
`

a
n
d

p
r
i
c
e
s
;

n
o

g
l
o
b
a
l

p
r
o
v
i
d
e
r

f
l
a
g

-

*
*
P
e
e
r
s
,

n
o
t

s
u
b
o
r
d
i
n
a
t
e
s
*
*

-

A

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
n
g

p
r
o
f
i
l
e

g
e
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

s
u
b
a
g
e
n
t

a
n
d

t
e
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

o
n

o
n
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
g
a
t
e
.
p
y
#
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
G
a
t
e
]
]

h
o
l
d
s

t
h
e

c
a
l
l
s

t
h
a
t

r
e
l
e
a
s
e

w
o
r
k

-

*
*
R
e
a
l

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
*
*

-

D
i
s
c
o
v
e
r
y
,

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
,

g
e
n
e
r
i
c

t
o
o
l

d
i
s
p
a
t
c
h
,

a
n
d

p
l
u
g
i
n
-
o
w
n
e
d

U
I

b
u
n
d
l
e
s

#
#
#

2
.

S
y
s
t
e
m

L
a
y
e
r
s

T
h
e

l
a
y
e
r
s

a

t
u
r
n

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
,

f
r
o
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

d
o
w
n

t
o

t
h
e

s
e
r
v
i
c
e
s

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
.

#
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

L
a
y
e
r

W
h
e
r
e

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

s
e
c
r
e
t
s

a
n
d

o
v
e
r
r
i
d
e
s

a
r
e

r
e
a
d

f
r
o
m
.

-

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

f
i
l
e
:

`
{
c
o
n
f
i
g
}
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

-

S
e
c
r
e
t
s
:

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

w
i
t
h

`
$
{
e
n
v
:
V
A
R
_
N
A
M
E
}
`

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

-

O
v
e
r
r
i
d
e
s
:

`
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
*
`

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

-

E
x
t
e
r
n
a
l

t
o
o
l
s
:

`
{
c
o
n
f
i
g
}
/
m
c
p
.
j
s
o
n
`

f
o
r

M
C
P

s
e
r
v
e
r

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

#
#
#
#

R
u
n
t
i
m
e

L
a
y
e
r

T
h
e

s
e
r
v
i
c
e
s

a

l
i
v
e

t
u
r
n

r
u
n
s

o
n
.

-

*
*
D
u
r
a
b
l
e

b
a
c
k
e
n
d
*
*

-

P
o
s
t
g
r
e
S
Q
L

o
n

:
5
4
3
4

h
o
l
d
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

s
t
e
p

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
i
o
n

b
u
s

r
e
c
o
r
d
s
,

o
v
e
r

t
h
e

o
n
e

p
o
o
l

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
p
o
s
t
g
r
e
s
.
p
y
#
d
s
n
]
]

n
a
m
e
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

a
n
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
*
*

-

`
F
i
l
e
M
e
m
o
r
y
S
t
o
r
e
`

n
o
t
e
b
o
o
k

i
n
j
e
c
t
e
d

e
v
e
r
y

r
e
q
u
e
s
t
,

t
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
,

s
t
e
p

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

w
i
t
h

k
e
y
w
o
r
d

r
e
c
a
l
l
,

a
l
l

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
c
o
n
t
e
x
t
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
.
p
y
#
b
u
i
l
d
_
c
o
n
t
e
x
t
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
]
]

-

*
*
P
l
u
g
i
n

S
y
s
t
e
m
*
*

-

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

U
I

b
r
i
d
g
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
L
i
v
e

r
u
n

h
o
s
t
*
*

-

O
n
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

p
e
r
s
i
s
t
e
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

#
#
#

3
.

K
e
y

D
e
s
i
g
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

s
y
s
t
e
m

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

s
e
v
e
r
a
l

k
e
y

d
e
s
i
g
n

p
a
t
t
e
r
n
s
:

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
-
c
e
n
t
r
i
c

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
*
*

-

N
o

g
l
o
b
a
l

p
r
o
v
i
d
e
r

f
l
a
g

-

*
*
F
r
a
m
e
w
o
r
k
-
a
g
n
o
s
t
i
c

c
o
r
e
*
*

-

W
o
r
k
s

w
i
t
h

a
n
y

O
p
e
n
A
I
-
c
o
m
p
a
t
i
b
l
e

p
r
o
v
i
d
e
r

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
l
o
o
p

e
x
e
c
u
t
i
o
n
*
*

-

O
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

r
u
l
e
s
e
t
,

o
n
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

a
n
s
w
e
r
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

b
e
h
a
l
f

-

*
*
P
l
u
g
i
n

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
*
*

-

E
x
t
e
n
s
i
b
l
e

w
i
t
h

r
u
n
t
i
m
e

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

-

L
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

a
n
d

r
e
c
a
l
l

-

*
*
T
w
o

h
i
s
t
o
r
y

t
r
a
c
k
s
*
*

-

A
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

b
e
s
i
d
e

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

#
#

C
o
m
p
o
n
e
n
t

R
e
l
a
t
i
o
n
s
h
i
p
s

H
o
w

t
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
b
o
v
e

f
i
t

t
o
g
e
t
h
e
r

w
h
i
l
e

a

t
u
r
n

r
u
n
s
.

`
`
`

┌
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
┐

│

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

│

├
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
┤

│

┌
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
┐

│

│

│

C
o
r
e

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

│

│

│

│

┌
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
┐

│

│

│

│

│

A
g
e
n
t

R
o
s
t
e
r

(
g
e
n
e
r
a
l
,

p
l
a
n
n
e
r
,

│

│

│

│

│

│

g
u
a
r
d
i
a
n
,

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

c
u
r
a
t
o
r
,

│

│

│

│

│

│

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
,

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
)

│

│

│

│

│

└
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
┘

│

│

│

│

┌
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
┐

│

│

│

│

P
l
u
g
i
n

S
y
s
t
e
m

(
D
i
s
c
o
v
e
r
y
,

C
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
,

U
I
)

│

│

│

│

│

│

┌
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
┘

│

│

│

┌
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
┐

│

│

│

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

L
a
y
e
r

(
P
r
o
v
i
d
e
r
s
,

S
e
c
r
e
t
s
,

O
v
e
r
r
i
d
e
s
)

│

│

│

│

│

┌
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
┘

│

│

│

┌
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
┐

│

│

│

│

M
e
m
o
r
y

L
a
y
e
r

(
H
i
n
d
s
i
g
h
t
,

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
,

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
)

│

│

│

│

│

│

┌
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
┘

│

│

└
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
┘

└
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
─
┘

`
`
`

#
#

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

D
e
c
i
s
i
o
n
s

a
n
d

P
r
i
n
c
i
p
l
e
s

T
h
e

s
t
a
n
d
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

b
e
h
i
n
d

t
h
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
,

e
a
c
h

w
i
t
h

i
t
s

r
a
t
i
o
n
a
l
e
.

#
#
#

F
r
a
m
e
w
o
r
k

A
g
n
o
s
t
i
c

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

t
a
l
k
s

t
o

a
n
y

O
p
e
n
A
I
-
c
o
m
p
a
t
i
b
l
e

p
r
o
v
i
d
e
r

w
i
t
h
o
u
t

c
o
d
e

c
h
a
n
g
e
s
.

-

*
*
D
e
c
i
s
i
o
n
*
*
:

T
h
e

s
y
s
t
e
m

w
o
r
k
s

w
i
t
h

a
n
y

O
p
e
n
A
I
-
c
o
m
p
a
t
i
b
l
e

p
r
o
v
i
d
e
r

-

*
*
R
a
t
i
o
n
a
l
e
*
*
:

E
n
a
b
l
e
s

f
l
e
x
i
b
i
l
i
t
y

i
n

m
o
d
e
l

s
e
l
e
c
t
i
o
n

a
n
d

d
e
p
l
o
y
m
e
n
t

-

*
*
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
*
*
:

P
r
o
v
i
d
e
r
-
c
e
n
t
r
i
c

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

w
i
t
h

n
o

g
l
o
b
a
l

p
r
o
v
i
d
e
r

f
l
a
g

-

*
*
B
e
n
e
f
i
t
s
*
*
:

Z
e
r
o

c
o
d
e

c
h
a
n
g
e
s

r
e
q
u
i
r
e
d

f
o
r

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
s

#
#
#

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
v
e
r
y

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

p
a
s
s
e
s

a

g
a
t
e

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
;

t
h
e

s
y
s
t
e
m

n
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
s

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

b
e
h
a
l
f
.

-

*
*
D
e
c
i
s
i
o
n
*
*
:

A
l
l

m
a
j
o
r

a
c
t
i
o
n
s

r
e
q
u
i
r
e

e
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

-

*
*
R
a
t
i
o
n
a
l
e
*
*
:

P
r
e
v
e
n
t
s

u
n
i
n
t
e
n
d
e
d

b
e
h
a
v
i
o
r

a
n
d

e
n
s
u
r
e
s

s
a
f
e
t
y

-

*
*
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
*
*
:

R
i
s
k

g
a
t
e
s
,

a
p
p
r
o
v
a
l

p
o
i
n
t
s
,

a
n
d

r
e
v
i
e
w

c
y
c
l
e
s

-

*
*
B
e
n
e
f
i
t
s
*
*
:

C
o
n
t
r
o
l
l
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
,

s
a
f
e
t
y

g
u
a
r
a
n
t
e
e
s
,

a
n
d

a
u
d
i
t
a
b
i
l
i
t
y

#
#
#

P
l
u
g
i
n

E
x
t
e
n
s
i
b
i
l
i
t
y

P
l
u
g
i
n
s

a
r
e

d
i
s
c
o
v
e
r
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

a
n
d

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

a
n
d

U
I
.

-

*
*
D
e
c
i
s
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
R
a
t
i
o
n
a
l
e
*
*
:

E
n
a
b
l
e
s

e
x
t
e
n
s
i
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
o
u
t

m
o
d
i
f
y
i
n
g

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

-

*
*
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
*
*
:

P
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
,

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
i
s
p
a
t
c
h
,

a
n
d

U
I

b
u
n
d
l
e
s

-

*
*
B
e
n
e
f
i
t
s
*
*
:

F
l
e
x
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
,

r
u
n
t
i
m
e

c
u
s
t
o
m
i
z
a
t
i
o
n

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

L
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

s
u
r
v
i
v
e
s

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
r
o
u
g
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

a
n
d

r
e
c
a
l
l
.

-

*
*
D
e
c
i
s
i
o
n
*
*
:

L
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

a
n
d

r
e
c
a
l
l

-

*
*
R
a
t
i
o
n
a
l
e
*
*
:

E
n
a
b
l
e
s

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
o
n

a
n
d

l
e
a
r
n
i
n
g

a
c
r
o
s
s

s
e
s
s
i
o
n
s

-

*
*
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
,

k
e
y
w
o
r
d

r
e
c
a
l
l
,

a
n
d

s
t
e
p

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
B
e
n
e
f
i
t
s
*
*
:

S
h
a
r
e
d

k
n
o
w
l
e
d
g
e
,

i
m
p
r
o
v
e
d

p
e
r
f
o
r
m
a
n
c
e
,

a
n
d

c
o
n
t
e
x
t

r
e
t
e
n
t
i
o
n

#
#

S
y
s
t
e
m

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

a
n
d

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

t
h
e

s
y
s
t
e
m

d
o
e
s

n
o
t

c
r
o
s
s
.

#
#
#

G
i
t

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

R
e
m
o
t
e

g
i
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

n
e
v
e
r

r
u
n

w
i
t
h
o
u
t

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

a
p
p
r
o
v
a
l
.

-

*
*
D
e
c
i
s
i
o
n
*
*
:

N
o

r
e
m
o
t
e

g
i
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
.

-

*
*
R
a
t
i
o
n
a
l
e
*
*
:

P
r
e
v
e
n
t
s

u
n
i
n
t
e
n
d
e
d

c
h
a
n
g
e
s

t
o

r
e
m
o
t
e

r
e
p
o
s
i
t
o
r
i
e
s

-

*
*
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
*
*
:

A
l
l

g
i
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

r
e
q
u
i
r
e

u
s
e
r

a
p
p
r
o
v
a
l

-

*
*
B
e
n
e
f
i
t
s
*
*
:

S
a
f
e
t
y
,

p
r
e
v
e
n
t
i
o
n

o
f

a
c
c
i
d
e
n
t
a
l

c
o
m
m
i
t
s
,

a
n
d

c
o
n
t
r
o
l
l
e
d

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

#
#
#

M
e
m
o
r
y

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

M
e
m
o
r
y

g
r
o
w
t
h

i
s

b
o
u
n
d
e
d

b
y

a
u
t
o
m
a
t
i
c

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
.

-

*
*
D
e
c
i
s
i
o
n
*
*
:

M
e
m
o
r
y

i
s

a
u
t
o
m
a
t
i
c
a
l
l
y

m
a
n
a
g
e
d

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
R
a
t
i
o
n
a
l
e
*
*
:

P
r
e
v
e
n
t
s

m
e
m
o
r
y

b
l
o
a
t

a
n
d

e
n
s
u
r
e
s

o
p
t
i
m
a
l

p
e
r
f
o
r
m
a
n
c
e

-

*
*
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
B
e
n
e
f
i
t
s
*
*
:

E
f
f
i
c
i
e
n
t

m
e
m
o
r
y

u
s
a
g
e
,

l
o
n
g
-
t
e
r
m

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
,

a
n
d

p
e
r
f
o
r
m
a
n
c
e

#
#

K
e
y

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

H
o
w

a

t
u
r
n
,

a

t
a
s
k

a
n
d

a

t
o
o
l

c
a
l
l

m
o
v
e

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
y
s
t
e
m
.

#
#
#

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

S
u
r
f
a
c
e

P
e
e
r
s

a
r
e

f
u
l
l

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
,

n
o
t

b
l
a
c
k

b
o
x
e
s
:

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
e
d

r
u
n

i
s

v
i
s
i
b
l
e
,

a
u
d
i
t
a
b
l
e

a
n
d

s
t
e
e
r
a
b
l
e
,

a
n
d

a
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

r
e
l
e
a
s
e
s

w
o
r
k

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

u
s
e
r
.

-

*
*
D
e
c
i
s
i
o
n
*
*
:

P
e
e
r
s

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
e
d

t
a
s
k
s
,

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
s

m
a
s
t
e
r

-

*
*
R
a
t
i
o
n
a
l
e
*
*
:

A

d
e
l
e
g
a
t
e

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

f
o
l
l
o
w
e
d

i
s

a

b
l
a
c
k

b
o
x
;

a

p
e
e
r
'
s

s
e
s
s
i
o
n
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

a
n
d

s
t
e
e
r
i
n
g

a
r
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

t
o

r
e
a
d

a
n
d

c
h
a
n
g
e

-

*
*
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
*
*
:

O
n
e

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

s
u
r
f
a
c
e

b
u
i
l
t

o
n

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
c
r
e
a
t
e
_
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
o
o
l
s
e
t
`

+

`
c
r
e
a
t
e
_
t
e
a
m
_
t
o
o
l
s
e
t
`

(
t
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

e
n
g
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

—

a

m
e
m
b
e
r

i
s

a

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

s
u
b
a
g
e
n
t
)
,

w
i
t
h

t
h
e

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
g
a
t
e
.
p
y
#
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
G
a
t
e
]
]

r
a
i
s
e
s

`
A
p
p
r
o
v
a
l
R
e
q
u
i
r
e
d
`

f
r
o
m

`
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
`
,

s
o

a

c
a
l
l

t
h
a
t

s
t
a
r
t
s
,

h
a
n
d
s

w
o
r
k

t
o

o
r

s
t
e
e
r
s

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
a
r
d
.

A

w
r
a
p
p
e
r

t
o
o
l
s
e
t

c
a
n
n
o
t

d
o

t
h
i
s
:

`
A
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
`

i
s

r
e
a
d
-
o
n
l
y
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

a
r
e

b
u
i
l
t

b
y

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
.

A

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

o
f

i
t
s

o
w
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

l
i
b
r
a
r
y
-
m
i
n
t
e
d

c
h
a
t

t
r
a
c
e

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
,

t
h
e

s
i
d
e
b
a
r

l
i
n
k
s

i
t
,

a
n
d

o
p
e
n
i
n
g

i
t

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

(
s
e
e

"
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
"

i
n

t
e
c
h
n
i
c
a
l
-
d
o
m
a
i
n
.
m
d
)

-

*
*
B
e
n
e
f
i
t
s
*
*
:

O
n
e

g
a
t
e
d

p
a
t
h

f
o
r

e
v
e
r
y

s
u
r
f
a
c
e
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
s

b
e
r
g

d
i
d

n
o
t

b
u
i
l
d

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

F
l
o
w

O
n
e

u
s
e
r

t
u
r
n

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

t
h
e

t
u
r
n

s
p
i
n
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
,

w
i
t
h

g
a
t
e
s

o
n
l
y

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
.

-

*
*
D
e
c
i
s
i
o
n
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

f
l
o
w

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

-

*
*
R
a
t
i
o
n
a
l
e
*
*
:

C
l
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

p
a
t
h

w
i
t
h

s
a
f
e
t
y

c
h
e
c
k
s

-

*
*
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
*
*
:

O
n
e

t
u
r
n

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
;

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

b
u
i
l
t

b
y

t
h
e

s
i
n
g
l
e

`
b
u
i
l
d
_
a
g
e
n
t
`

a
s
s
e
m
b
l
y

-

*
*
B
e
n
e
f
i
t
s
*
*
:

P
r
e
d
i
c
t
a
b
l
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
,

c
l
e
a
r

a
u
d
i
t

t
r
a
i
l
,

a
n
d

s
a
f
e
t
y

#
#
#

T
a
s
k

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

T
a
s
k
s

m
o
v
e

f
r
o
m

i
n
i
t
i
a
t
i
o
n

t
h
r
o
u
g
h

e
x
e
c
u
t
i
o
n

a
n
d

r
e
v
i
e
w

t
o

a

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
c
o
m
e
.

-

*
*
D
e
c
i
s
i
o
n
*
*
:

C
o
m
p
l
e
t
e

t
a
s
k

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
R
a
t
i
o
n
a
l
e
*
*
:

F
u
l
l

l
i
f
e
c
y
c
l
e

f
o
r

c
o
m
p
l
e
x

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
*
*
:

T
a
s
k

i
n
i
t
i
a
t
i
o
n
,

e
x
e
c
u
t
i
o
n
,

r
e
v
i
e
w
,

a
n
d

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

-

*
*
B
e
n
e
f
i
t
s
*
*
:

C
o
m
p
l
e
t
e

w
o
r
k
f
l
o
w
,

a
u
d
i
t
a
b
i
l
i
t
y
,

a
n
d

p
r
o
p
e
r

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

#
#
#

T
o
o
l

S
y
s
t
e
m

O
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

d
e
c
i
d
e
s

w
h
a
t

r
u
n
s
,

w
h
a
t

p
a
r
k
s

a
n
d

w
h
a
t

i
s

r
e
f
u
s
e
d
.

-

*
*
D
e
c
i
s
i
o
n
*
*
:

O
n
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

t
o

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

a
s

a

c
o
n
s
o
l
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

-

*
*
R
a
t
i
o
n
a
l
e
*
*
:

A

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

w
o
u
l
d

a
n
s
w
e
r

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

n
e
v
e
r

s
a
w
,

a
n
d

a

r
i
s
k

c
l
a
s
s

o
n

a

t
o
o
l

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

a

c
o
m
m
a
n
d

-

*
*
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
*
*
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

d
e
n
y

→

p
r
e
s
e
t

d
e
n
i
a
l
s

→

a
s
k

→

a
l
l
o
w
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

e
v
e
r
y

o
t
h
e
r

g
a
t
e

u
s
e
s
.

D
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

a
n
d

h
i
d
e
s

i
t

f
r
o
m

t
h
e

s
c
h
e
m
a
;

a

r
e
a
d
-
o
n
l
y

p
r
o
f
i
l
e

a
l
w
a
y
s

c
o
m
p
i
l
e
s

r
e
a
d
-
o
n
l
y

-

*
*
B
e
n
e
f
i
t
s
*
*
:

O
n
e

p
o
l
i
c
y
,

o
n
e

s
u
r
f
a
c
e
,

a
n
d

a

r
u
l
e

o
r
d
e
r

a

b
r
o
a
d

a
l
l
o
w

c
a
n
n
o
t

o
v
e
r
r
i
d
e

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

B
a
c
k
e
n
d

S
t
a
t
e

t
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

a

r
e
s
t
a
r
t

l
i
v
e
s

i
n

P
o
s
t
g
r
e
S
Q
L
,

o
v
e
r

o
n
e

p
o
o
l
.

-

*
*
D
e
c
i
s
i
o
n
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
S
Q
L

o
n

:
5
4
3
4

h
o
l
d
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

s
t
e
p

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

a
n
d

m
e
s
s
a
g
e
-
b
u
s

r
e
c
o
r
d
s

-

*
*
R
a
t
i
o
n
a
l
e
*
*
:

A

p
a
r
k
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

m
u
s
t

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

t
h
a
t

p
a
r
k
e
d

i
t
,

a
n
d

e
v
e
r
y

s
t
o
r
e

r
e
a
d
i
n
g

i
t
s

o
w
n

d
a
t
a
b
a
s
e

d
r
i
f
t
s

-

*
*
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
*
*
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
p
o
s
t
g
r
e
s
.
p
y
#
d
s
n
]
]

n
a
m
e
s

t
h
e

D
S
N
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
,

s
t
e
p

a
n
d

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

t
h
a
t

p
o
o
l

-

*
*
B
e
n
e
f
i
t
s
*
*
:

A
n

a
p
p
r
o
v
a
l

p
a
r
k

r
e
s
u
m
e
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
,

a
n
d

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
o
p
`

s
t
o
p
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

t
o
o

#
#
#

T
w
o

H
i
s
t
o
r
y

T
r
a
c
k
s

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

a
n
d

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

i
s

s
e
n
t

a
r
e

t
w
o

d
i
f
f
e
r
e
n
t

t
h
i
n
g
s
.

-

*
*
D
e
c
i
s
i
o
n
*
*
:

A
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

b
e
s
i
d
e

a

d
e
r
i
v
e
d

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

-

*
*
R
a
t
i
o
n
a
l
e
*
*
:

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

s
h
r
i
n
k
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
,

n
o
t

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

—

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

w
o
u
l
d

d
e
s
t
r
o
y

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

-

*
*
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
*
*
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
;

a

c
o
r
r
u
p
t

v
i
e
w

i
s

d
i
s
c
a
r
d
e
d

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

-

*
*
B
e
n
e
f
i
t
s
*
*
:

R
e
s
t
o
r
e
s

k
e
e
p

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

t
u
r
n

w
h
i
l
e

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

a

b
o
u
n
d
e
d

r
e
q
u
e
s
t
,

a
n
d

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
/
c
o
m
p
a
c
t
`

c
a
n

r
e
p
o
r
t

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
r

r
e
w
r
i
t
i
n
g

#
#
#

P
l
a
n

S
t
o
r
e

T
h
e

p
l
a
n

i
s

b
e
r
g
'
s

o
w
n
,

a
t

p
r
o
j
e
c
t

s
c
o
p
e
,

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
.

-

*
*
D
e
c
i
s
i
o
n
*
*
:

O
n
e

n
a
t
i
v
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
`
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

-

*
*
R
a
t
i
o
n
a
l
e
*
*
:

A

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

-

*
*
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
*
*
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
#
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
]
]

r
e
s
o
l
v
e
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
'
s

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

b
i
n
d
s

e
v
e
r
y

t
o
o
l
'
s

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

o
u
t

o
f

t
h
e

m
o
d
e
l
-
v
i
s
i
b
l
e

s
c
h
e
m
a

-

*
*
B
e
n
e
f
i
t
s
*
*
:

O
n
e

l
i
s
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

a
n
d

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
,

s
h
a
r
e
d

b
y

t
h
e

p
a
n
e
l

a
n
d

e
v
e
r
y

t
u
r
n

