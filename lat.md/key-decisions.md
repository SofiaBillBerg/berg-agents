
#

K
e
y

D
e
s
i
g
n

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

k
e
y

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
a
l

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
n
d

d
e
s
i
g
n

p
r
i
n
c
i
p
l
e
s

t
h
a
t

g
u
i
d
e

t
h
e

d
e
v
e
l
o
p
m
e
n
t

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

D
e
s
i
g
n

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

p
r
i
n
c
i
p
l
e
s

e
v
e
r
y

p
a
r
t

o
f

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

a
r
o
u
n
d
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

2
.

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
t
r
a
t
e
g
y

H
o
w

p
r
o
v
i
d
e
r
s

a
n
d

s
e
c
r
e
t
s

a
r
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
.

#
#
#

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

E
a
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

b
l
o
c
k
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

E
a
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

h
a
s

i
t
s

o
w
n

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

b
l
o
c
k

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
l
l
o
w
s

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

w
i
t
h

d
i
f
f
e
r
e
n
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
i
e
s

a
n
d

r
e
q
u
i
r
e
m
e
n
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
i
l
i
t
y
,

s
e
p
a
r
a
t
i
o
n

o
f

c
o
n
c
e
r
n
s
,

a
n
d

e
a
s
y

p
r
o
v
i
d
e
r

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

S
e
c
r
e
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

S
e
c
r
e
t
s

l
i
v
e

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

f
i
l
e
,

r
e
f
e
r
e
n
c
e
d

b
y

n
a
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

S
e
c
r
e
t
s

s
t
o
r
e
d

i
n

`
.
e
n
v
`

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

K
e
e
p
s

s
e
n
s
i
t
i
v
e

i
n
f
o
r
m
a
t
i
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

f
r
o
m

c
o
d
e
b
a
s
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

i
n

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
e
c
u
r
i
t
y
,

s
e
p
a
r
a
t
i
o
n

o
f

c
o
n
c
e
r
n
s
,

a
n
d

e
a
s
y

s
e
c
r
e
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

#
#

3
.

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

4
.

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

`
r
u
n
_
t
u
r
n
`

i
n

`
c
o
r
e
/
t
u
r
n
.
p
y
`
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

T
o
o
l
s

a
r
e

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

g
e
n
e
r
i
c
a
l
l
y
,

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
e
s

d
e
c
i
d
i
n
g

w
h
a
t

n
e
e
d
s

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

G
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

w
i
t
h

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
l
e
x
i
b
l
e

t
o
o
l

s
y
s
t
e
m

t
h
a
t

a
d
a
p
t
s

t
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
e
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
x
t
e
n
s
i
b
l
e

t
o
o
l
s
,

r
u
n
t
i
m
e

a
d
a
p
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

c
l
e
a
r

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

#
#

5
.

K
e
y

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
a
l

D
e
c
i
s
i
o
n
s

f
r
o
m

D
e
c
i
s
i
o
n
s

L
o
g

O
u
t
c
o
m
e
s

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
e
c
i
s
i
o
n
s

l
o
g

t
h
a
t

s
h
a
p
e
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

R
u
n
s

a
r
e

s
e
r
v
e
r
-
o
w
n
e
d
:

o
n
e

l
i
v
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

o
w
n
e
d

b
y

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

s
t
a
r
t
e
d

i
t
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

S
e
r
v
e
r
-
o
w
n
e
d

r
u
n
s

-

o
n
e

l
i
v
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

h
e
l
d

b
y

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

s
e
s
s
i
o
n

t
e
r
m
i
n
a
t
i
o
n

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

p
r
o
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

S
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

m
a
n
a
g
e
d

b
y

s
e
r
v
e
r

p
r
o
c
e
s
s
;

c
l
o
s
i
n
g

a

s
t
r
e
a
m

n
e
v
e
r

c
a
n
c
e
l
s

a

r
u
n
,

`
s
t
o
p
`

d
o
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

R
e
l
i
a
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

p
r
o
p
e
r

l
i
f
e
c
y
c
l
e

h
a
n
d
l
i
n
g

#
#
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

i
s

t
h
e

c
o
r
e
;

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

a
r
e

o
p
t
i
o
n
a
l

p
l
u
g
i
n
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

i
s

c
o
r
e
,

H
i
n
d
s
i
g
h
t
/
M
e
m
P
a
l
a
c
e

o
p
t
i
o
n
a
l

p
l
u
g
i
n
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

S
e
p
a
r
a
t
e
s

c
o
n
c
e
r
n
s

b
e
t
w
e
e
n

c
o
r
e

f
u
n
c
t
i
o
n
a
l
i
t
y

a
n
d

o
p
t
i
o
n
a
l

f
e
a
t
u
r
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

C
o
r
e

d
e
p
e
n
d
s

o
n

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
,

p
l
u
g
i
n
s

c
o
n
n
e
c
t

t
o

i
t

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

e
a
s
y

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
,

a
n
d

c
l
e
a
r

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

#
#
#

R
o
u
t
e
r

S
t
a
t
i
s
t
i
c
s

O
n
e

m
o
d
u
l
e

a
n
d

o
n
e

r
e
c
o
r
d

s
h
a
p
e

o
w
n

e
v
e
r
y

s
t
a
t
i
s
t
i
c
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

r
o
u
t
e
r
-
s
t
a
t
s

m
o
d
u
l
e

a
n
d

O
N
E

r
e
c
o
r
d

s
h
a
p
e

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
i
s
t
i
c
s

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
n
s
i
s
t
e
n
t

r
e
c
o
r
d

s
t
r
u
c
t
u
r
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

`
c
o
r
e
/
r
o
u
t
e
r
_
s
t
a
t
s
.
p
y
`

o
w
n
s

`
O
u
t
c
o
m
e
S
t
o
r
e
`
,

`
b
u
i
l
d
_
r
o
u
t
e
r
_
s
t
a
t
s
_
e
n
t
r
y
`
,

`
r
e
c
o
m
m
e
n
d
a
t
i
o
n
_
f
r
o
m
_
s
t
a
t
s
`
,

`
R
o
u
t
e
r
S
t
a
t
s
`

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
s
i
s
t
e
n
t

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
,

s
i
n
g
l
e

s
o
u
r
c
e

o
f

t
r
u
t
h
,

a
n
d

u
n
i
f
i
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

#
#
#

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

S
e
s
s
i
o
n
s

a
n
d

o
u
t
c
o
m
e
s

p
e
r
s
i
s
t

i
n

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

P
o
s
t
g
r
e
s

d
a
t
a
b
a
s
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

S
e
s
s
i
o
n
s

a
n
d

o
u
t
c
o
m
e
s

p
e
r
s
i
s
t

i
n

P
o
s
t
g
r
e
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

m
o
d
u
l
e

o
w
n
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

O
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

o
u
t
c
o
m
e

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
,

a
n
d

a

s
t
o
r
e

t
h
a
t

o
w
n
s

i
t
s

o
w
n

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
,

s
t
e
p

a
n
d

o
u
t
c
o
m
e
s

s
t
o
r
e
s

o
n

t
h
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
p
o
o
l
]
]

s
t
a
r
t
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

S
h
a
r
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

a
c
r
o
s
s

p
r
o
j
e
c
t
s
,

c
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
i
s
t
i
c
s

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
,

a
n
d

a

r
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

#
#
#

T
u
r
n

S
p
i
n
e

T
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
s

t
h
e

s
i
n
g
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

t
u
r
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

T
u
r
n

s
p
i
n
e

-

`
c
o
r
e
/
t
u
r
n
.
p
y
`

(
`
r
u
n
_
t
u
r
n
`
,

`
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
_
o
u
t
c
o
m
e
`
,

`
T
u
r
n
R
e
s
u
l
t
`
)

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

S
i
n
g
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

p
a
t
h

f
o
r

a
l
l

t
u
r
n
s
,

o
n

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

o
w
n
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
s
i
s
t
e
n
t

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
,

u
n
i
f
i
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
,

a
n
d

r
e
l
i
a
b
l
e

t
u
r
n

p
r
o
c
e
s
s
i
n
g

#
#
#

S
e
r
v
e
r
-
O
w
n
e
d

R
u
n
s

A

r
u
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

s
e
r
v
e
r
,

s
o

c
l
o
s
i
n
g

a

t
a
b

n
e
v
e
r

c
a
n
c
e
l
s

i
t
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

l
i
v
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

o
w
n
e
d

b
y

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

s
t
a
r
t
e
d

i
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

A
n

H
T
T
P

d
i
s
c
o
n
n
e
c
t

o
r

a

p
a
g
e

r
e
l
o
a
d

i
s

n
o
t

a

r
e
q
u
e
s
t

t
o

a
b
a
n
d
o
n

w
o
r
k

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
,

s
t
e
e
r
s

o
r

r
e
s
u
m
e
s
;

c
l
o
s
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

s
t
o
p
s

n
o
t
h
i
n
g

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

m
i
d
-
r
u
n

m
e
s
s
a
g
e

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
,

a
n
d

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

t
h
e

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

#
#

6
.

S
e
s
s
i
o
n

M
o
d
e
l

D
e
c
i
s
i
o
n
s

H
o
w

a

s
e
s
s
i
o
n

i
s

i
d
e
n
t
i
f
i
e
d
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

a
n
d

r
e
s
t
o
r
e
d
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

I
d
e
n
t
i
t
y

A

s
e
s
s
i
o
n

i
d

n
a
m
e
s

i
t
s

p
r
o
j
e
c
t
,

a
n
d

o
n
l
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

m
i
n
t
s

i
t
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

S
e
s
s
i
o
n

i
d

n
a
m
e
s

i
t
s

p
r
o
j
e
c
t

(
`
<
u
u
i
d
-
h
e
x
>
_
_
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
`
)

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
s
u
r
e
s

s
e
s
s
i
o
n

i
d
e
n
t
i
f
i
c
a
t
i
o
n

i
s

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

a
n
d

p
r
o
j
e
c
t
-
a
w
a
r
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

S
e
s
s
i
o
n

I
D

m
i
n
t
e
d

i
n

s
i
n
g
l
e

l
o
c
a
t
i
o
n
,

c
l
i
e
n
t

n
e
v
e
r

m
i
n
t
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
l
e
a
r

p
r
o
j
e
c
t

a
s
s
o
c
i
a
t
i
o
n
,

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

I
D

f
o
r
m
a
t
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
e
s
s
i
o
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

H
i
s
t
o
r
y

i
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

e
v
e
r
y

c
o
m
p
l
e
t
e
d

t
u
r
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
s
t
o
r
e
s

i
t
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

h
i
s
t
o
r
y
;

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

a
u
t
o
s
a
v
e

t
o

J
S
O
N
L

a
s

a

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
o
p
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

E
n
s
u
r
e
s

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

i
s

p
r
e
s
e
r
v
e
d

a
n
d

a
v
a
i
l
a
b
l
e

f
o
r

f
u
t
u
r
e

r
e
f
e
r
e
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

O
n
e

r
e
c
o
r
d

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

i
n

t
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
]
]
)
,

p
l
u
s

a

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
l
i
a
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

h
i
s
t
o
r
y
,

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
a
t
e
,

a
n
d

e
a
s
y

r
e
c
o
v
e
r
y

#
#
#

W
o
r
k
i
n
g

H
i
s
t
o
r
y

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

s
e
n
t

i
s

d
e
r
i
v
e
d
,

a
n
d

n
e
v
e
r

a

r
e
w
r
i
t
e

o
f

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
u
m
m
a
r
y

p
l
u
s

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

i
s

s
t
o
r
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

r
e
c
o
r
d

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

m
u
s
t

s
h
r
i
n
k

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

w
i
t
h
o
u
t

d
e
s
t
r
o
y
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

i
s

u
s
e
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

T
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

k
e
e
p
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
,

a
n
d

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

#
#

7
.

M
e
m
o
r
y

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

H
o
w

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
d
.

#
#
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

H
u
m
a
n

a
n
d

a
g
e
n
t

b
o
t
h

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
e

t
h
e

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

H
u
m
a
n

+

a
g
e
n
t

b
o
t
h

r
e
a
d
/
w
r
i
t
e
,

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

s
h
a
d
o
w
i
n
g

g
l
o
b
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
v
e

i
n
t
e
r
a
c
t
i
o
n

w
h
e
r
e

b
o
t
h

p
a
r
t
i
e
s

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

t
o

s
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

`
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
`
,

`
r
e
a
d
`
,

`
w
r
i
t
e
`
,

`
a
p
p
e
n
d
`
,

`
r
e
n
d
e
r
`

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
]
]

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

o
w
n
e
r
s
h
i
p
,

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

e
d
i
t
i
n
g
,

a
n
d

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

a
c
c
e
s
s

p
a
t
t
e
r
n
s

#
#
#

T
h
e

M
e
m
o
r
y

N
o
t
e
b
o
o
k

T
h
e

n
o
t
e
b
o
o
k

i
s

n
a
t
i
v
e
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
:

a

`
M
E
M
O
R
Y
.
m
d
`

t
h
e

m
o
d
e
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

o
v
e
r

a

w
o
r
k
s
p
a
c
e

p
i
n
n
e
d

t
o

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

c
o
n
f
i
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
,

a
t
t
a
c
h
e
d

b
y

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

p
r
o
f
i
l
e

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

b
e
h
i
n
d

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

c
a
n

b
e

s
w
i
t
c
h
e
d

o
f
f

m
i
d
-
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
,

a
n
d

a

s
e
c
o
n
d

s
t
o
r
e

w
o
u
l
d

p
u
t

t
h
e

n
o
t
e
b
o
o
k

s
o
m
e
w
h
e
r
e

i
t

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
a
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
m
e
m
o
r
y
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

b
u
i
l
d
s

i
t

w
i
t
h

a
n

e
m
p
t
y

n
a
m
e
s
p
a
c
e
,

s
o

f
i
l
e
s

l
a
n
d

a
t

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
e
m
o
r
y
/
M
E
M
O
R
Y
.
m
d
`
;

t
h
e
r
e

i
s

n
o

S
Q
L
i
t
e

f
a
l
l
b
a
c
k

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
l
a
i
n

M
a
r
k
d
o
w
n
,

g
r
e
p
-
a
b
l
e
,

v
e
r
s
i
o
n
-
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
,

a
n
d

p
r
e
s
e
n
t

i
n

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

k
e
e
p
s

m
e
m
o
r
y

b
o
u
n
d
e
d

w
h
i
l
e

i
m
p
o
r
t
a
n
t

d
a
t
a

s
u
r
v
i
v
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

w
i
t
h

a

n
o
-
L
L
M

f
a
l
l
b
a
c
k
,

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

M
e
m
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

e
d
i
t
s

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
n
t
l
y

w
h
i
l
e

t
h
e

m
e
m
o
r
y

b
l
o
c
k

i
s

r
e
q
u
e
s
t
-
o
n
l
y
,

s
o

a

p
r
e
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

i
n
j
e
c
t
i
o
n

w
o
u
l
d

b
e

d
i
s
c
a
r
d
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

`
T
i
e
r
e
d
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
`

(
d
e
d
u
p
e

r
e
a
d
s
,

c
l
e
a
r

o
l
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
,

c
l
a
m
p

a
n

o
v
e
r
s
i
z
e
d

p
a
r
t
,

t
h
e
n

s
u
m
m
a
r
i
s
e
)

w
r
a
p
p
e
d

i
n

`
F
a
l
l
b
a
c
k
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
`

o
v
e
r

`
S
l
i
d
i
n
g
W
i
n
d
o
w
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
`
,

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
m
p
a
c
t
i
o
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
]
]
.

T
h
e

e
s
c
a
l
a
t
i
o
n

f
r
a
c
t
i
o
n

a
n
d

t
h
e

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
'
s

s
h
a
r
e

o
f

i
t

a
r
e

u
s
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

—

`
c
o
n
t
e
x
t
_
w
i
n
d
o
w
.
f
r
a
c
t
i
o
n
`

(
0
.
8
)

a
n
d

`
c
o
n
t
e
x
t
_
w
i
n
d
o
w
.
k
e
e
p
_
f
r
a
c
t
i
o
n
`

(
0
.
5
)
,

r
e
a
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
_
c
o
n
t
e
x
t
_
w
i
n
d
o
w
_
f
r
a
c
t
i
o
n
]
]

w
i
t
h

a

l
o
g
g
e
d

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

f
o
r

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

v
a
l
u
e
;

t
h
e

r
e
t
i
r
e
d

`
s
u
m
m
a
r
i
z
a
t
i
o
n
_
*
`

s
e
t
t
i
n
g
s

w
e
r
e

r
e
a
d

b
y

n
o
t
h
i
n
g

a
n
d

a
r
e

d
e
l
e
t
e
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

p
r
e
s
e
r
v
e
d

d
a
t
a
,

a
n
d

a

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

d
e
g
r
a
d
e
s

t
o

a

s
h
o
r
t
e
r

h
i
s
t
o
r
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

d
y
i
n
g

#
#
#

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

R
e
c
a
l
l

S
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
a
r
c
h

s
h
a
r
e

o
n
e

s
t
o
r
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

a
n
d

`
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
e
a
r
c
h
`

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

P
o
s
t
g
r
e
s

s
t
o
r
e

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

R
e
c
a
l
l

i
s

o
n
l
y

u
s
e
f
u
l

i
f

i
t

r
e
a
d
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

t
h
e

r
u
n
s

r
e
c
o
r
d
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

O
n
e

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

p
o
o
l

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
]
]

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
a
c
t
e
d
-
a
w
a
y

t
u
r
n
s

s
t
a
y

r
e
c
a
l
l
a
b
l
e

b
y

k
e
y
w
o
r
d

#
#

8
.

A
g
e
n
t

C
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

H
o
w

a
n

a
g
e
n
t

c
o
m
e
s

t
o

e
x
i
s
t
.

#
#
#

O
n
e

B
u
i
l
d

P
a
t
h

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

b
y

o
n
e

c
a
l
l
,

w
h
a
t
e
v
e
r

i
t
s

k
i
n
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

→

`
_
a
s
s
e
m
b
l
e
`

→

`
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
`

→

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

b
r
a
n
c
h

i
s

h
o
w

a
n

a
g
e
n
t
'
s

o
w
n

t
o
o
l
s

s
i
l
e
n
t
l
y

v
a
n
i
s
h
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

W
h
a
t

d
i
f
f
e
r
s

b
e
t
w
e
e
n

a
g
e
n
t
s

i
s

a

f
i
e
l
d

o
n

`
A
g
e
n
t
P
r
o
f
i
l
e
`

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
]
]
;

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

s
a
m
e

m
o
d
e
l
,

t
o
o
l
s

a
n
d

p
r
o
m
p
t
,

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

—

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

r
e
s
o
l
v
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

a
n
d

j
o
i
n

b
e
r
g
'
s

l
i
s
t
,

w
i
t
h

b
e
r
g
'
s

c
o
p
y

o
f

a

d
e
c
l
a
r
e
d

n
a
m
e

d
r
o
p
p
e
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

O
n
e

s
k
e
l
e
t
o
n
,

o
n
e

p
l
a
c
e

t
o

e
x
t
e
n
d
,

a
n
d

a

s
p
e
c

a
g
e
n
t

t
h
a
t

i
s

n
o
t

a

s
e
c
o
n
d
-
c
l
a
s
s

c
i
t
i
z
e
n

#
#
#

T
h
e

O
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

I
s

A
n

A
d
v
i
s
o
r

T
h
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
n
g

a
g
e
n
t

p
l
a
n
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

h
a
n
d

w
o
r
k

t
o

a

b
l
a
c
k

b
o
x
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

p
e
e
r
s

a
s

s
e
p
a
r
a
t
e
l
y
-
o
w
n
e
d

r
u
n
s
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

r
e
l
e
a
s
i
n
g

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

n
o
t

a

s
i
m
p
l
i
f
i
c
a
t
i
o
n

o
f

t
h
e

d
e
s
i
g
n
,

i
t

i
s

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
d
u
c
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
g
a
t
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

s
t
a
r
t
,

h
a
n
d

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

a

p
e
e
r
;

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
m
e
n
t

a
r
e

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

u
n
g
a
t
e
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

V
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

#
#
#

P
e
e
r
s

I
n
s
i
d
e
,

A
2
A

A
t

T
h
e

B
o
u
n
d
a
r
y

A
g
e
n
t
-
t
o
-
a
g
e
n
t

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

r
i
d
e
s

o
n
e

o
f

t
w
o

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

w
h
i
c
h

o
n
e

i
s

d
e
c
i
d
e
d

b
y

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

b
o
u
n
d
a
r
y
,

n
o
t

b
y

p
r
e
f
e
r
e
n
c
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

`
P
e
e
r
s
`

c
a
r
r
i
e
s

a
g
e
n
t
-
t
o
-
a
g
e
n
t

_
i
n
s
i
d
e
_

b
e
r
g
;

A
2
A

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

_
b
o
u
n
d
a
r
y
_

—

a
n

a
g
e
n
t

i
n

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
,

f
r
a
m
e
w
o
r
k

o
r

t
o
o
l

a
d
d
r
e
s
s
i
n
g

b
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

(
b
o
t
h

d
i
r
e
c
t
i
o
n
s
)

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
d

r
u
n

a
n
d

i
t
s

p
a
r
e
n
t

a
r
e

a
s
y
n
c
i
o

t
a
s
k
s

i
n

o
n
e

l
o
o
p
,

s
o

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

d
e
l
i
v
e
r
y

i
s

i
m
m
e
d
i
a
t
e

a
n
d

d
u
r
a
b
l
e

w
i
t
h
o
u
t

a

t
r
a
n
s
p
o
r
t
;

a

p
e
e
r

o
n

a
n
o
t
h
e
r

m
a
c
h
i
n
e

c
a
n
n
o
t

b
e

a

q
u
e
u
e

i
n

t
h
a
t

l
o
o
p
,

a
n
d

o
n
l
y

a

p
r
o
t
o
c
o
l

r
e
a
c
h
e
s

i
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
s
.
p
y
]
]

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
b
u
s
.
p
y
]
]

d
e
l
i
v
e
r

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

w
i
t
h

P
o
s
t
g
r
e
s

r
e
c
o
r
d
s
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
/
s
e
r
v
e
.
p
y
#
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
]
]

m
o
u
n
t
s

o
n
e

c
a
r
d

a
n
d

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

p
e
r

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

a
t

`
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
`
,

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
s

i
n
c
l
u
d
e
d
,

a
n
d

t
h
e

A
2
A

a
g
e
n
t

i
s

e
a
c
h

a
g
e
n
t

w
h
a
t
e
v
e
r

i
t
s

r
o
l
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

p
a
t
h

t
h
a
t

s
t
a
y
s

d
u
r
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

p
l
u
s

a

s
t
a
n
d
a
r
d
s

f
r
o
n
t

d
o
o
r

f
o
r

o
u
t
s
i
d
e

c
a
l
l
e
r
s
,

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

t
w
o

c
o
m
p
e
t
i
n
g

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

j
o
b

#
#

9
.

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
s

O
n
e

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

t
h
e

a
g
e
n
t

m
a
y

d
o
.

#
#
#

O
n
e

C
o
m
p
i
l
e
d

R
u
l
e
s
e
t

T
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

i
s

t
h
e

o
n
l
y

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

l
a
y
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

`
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
`

p
r
o
d
u
c
e
s

o
n
e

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

T
w
o

g
a
t
e
s

d
i
s
a
g
r
e
e

a
b
o
u
t

w
h
a
t

i
s

s
a
f
e
,

a
n
d

a

p
e
r
-
t
o
o
l

r
i
s
k

c
l
a
s
s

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

R
u
l
e

o
r
d
e
r

i
s

t
h
e

p
o
l
i
c
y

—

d
e
n
y

c
o
m
m
a
n
d
s
,

t
h
e

b
a
c
k
e
n
d

p
r
e
s
e
t
'
s

d
a
n
g
e
r
o
u
s
-
c
o
m
m
a
n
d

d
e
n
i
a
l
s
,

a
s
k

c
o
m
m
a
n
d
s
,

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
s

—

w
i
t
h

`
m
o
d
e
`

(
`
f
u
l
l
`

|

`
a
u
t
o
`

|

`
r
e
a
d
-
o
n
l
y
`
)

a
s

t
h
e

b
a
s
e
l
i
n
e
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

a
n
d

h
i
d
e
s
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
l
l
o
w

r
u
n
s
,

a
n
d

n
o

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

o
v
e
r
r
i
d
e

a

d
e
n
y

