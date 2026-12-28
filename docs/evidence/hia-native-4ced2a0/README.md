# Cold attempts on 4ced2a0

Two fresh Linux x86-64 checkouts of
`4ced2a00cc59444263aa2d658da73691e30fdc77`
returned exit 1 at the first step. Neither started M0. Both are excluded
from the [accepted runs](../../../experiments/hia_m3_agent/README.md).
The cold report includes cleanup and validation time. The qualification
deadline stayed at 180 seconds.

| CPUs | Elapsed ns | Cold report SHA-256 |
| --- | ---: | --- |
| 0,1,2,3,4,5,7 | 180242841278 | `e12efc5c638a76c16a527d7802ce79103d1f00f262f3779272da8c9d8d20a6c0` |
| 3,6,9,10,13,14 | 185800434792 | `386f82dcead8fef0c92a972afde179f8923b0c3cf25d4c1fd1d54aaf71d9bd13` |

The first run passed six of eleven checks. The private reports are retained
with the local trial data. Their digests identify the observations and do
not establish a unique cause for the elapsed times.
