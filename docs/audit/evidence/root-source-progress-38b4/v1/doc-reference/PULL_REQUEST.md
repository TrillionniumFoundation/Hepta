## Problem

The current main source gate fails because the documented-script check treats script paths inside absolute GitHub URLs as local repository references. The affected audit document contains two valid fixed-version historical/cross-repository links and one unqualified historical candidate path.

## Changes

- Keep the existing local-script pattern and missing-file rejection, and exclude matches located inside explicit HTTP(S) reference spans.
- Give the historical inline reference its exact commit URL.
- Add two tests against the actual checker: supported remote-reference forms and adjacent missing local references separated by spaces or newlines. All 11 existing test methods are unchanged.
- Update only the two changed Python source digests in the existing support contract. The generator and every other contract value are unchanged.

## Validation and scope

Eight focused checker tests passed with zero failures or skips. The full affected audit document now has zero unresolved local references against the complete fixed main tree, compared with three before the change. An independent source review recomputed both complete Git trees, checked all four changed paths, reversed the source/contract changes to the original bytes, and returned GO_SOURCE_CI.

This is a lexical documentation rule; it does not validate remote URL availability or authenticity. The normal repository CI must still regenerate/check the contract and run the complete required gates. No whole-tree or native qualification is claimed from the focused test result.

Base: 9821f0f6e07612eab26e564580aa465ecda02eb0
Head: 313d906560a1f82ad970f1ebcffd0c23206a1b03
Tree: b504ce3ad2c2c0c52271321d0e9dcfa30727c4a9
Independent review Git blob: f56d59664ef9a1db0298720dd61ec0e302bde69d
