"""Hand-written lexer and recursive-descent parser for the frozen §9 DSL."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final, Literal, TypeAlias, cast

from mythos.errors import QuerySyntaxError


_WORD: Final = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]*")
_INTEGER: Final = re.compile(r"-?[0-9]+")
_MOTIF: Final = re.compile(r"[A-Z][0-9]+(?:\.[0-9]+)*")
_ENTRY_TYPES: Final = frozenset(("narrative", "ritual", "calendar_custom"))


@dataclass(frozen=True)
class Location:
    line: int
    column: int


@dataclass(frozen=True)
class Token:
    kind: Literal["WORD", "INTEGER", "EQUALS", "LPAREN", "RPAREN", "EOF"]
    text: str
    location: Location


@dataclass(frozen=True)
class Predicate:
    field: str
    value: str


@dataclass(frozen=True)
class FindQuery:
    entry_type: str
    conditions: tuple[Predicate, ...]
    across_cultures: bool


@dataclass(frozen=True)
class CompareQuery:
    target: Literal["motif", "ritual_feature"]
    motif_code: str | None = None
    feature: Predicate | None = None


@dataclass(frozen=True)
class SliceQuery:
    year: int
    mode: Literal["attested", "extant"]
    show: str | None


@dataclass(frozen=True)
class TraceQuery:
    target: Literal["motif", "atu"]
    entry_id: str


Query: TypeAlias = FindQuery | CompareQuery | SliceQuery | TraceQuery


def _syntax(location: Location, message: str) -> QuerySyntaxError:
    return QuerySyntaxError(
        f"query syntax error at line {location.line}, column {location.column}: {message}"
    )


def tokenize(source: str) -> tuple[Token, ...]:
    """Tokenize without accepting quoted strings or unlisted punctuation."""

    tokens: list[Token] = []
    index = 0
    line = 1
    column = 1
    punctuation = {
        "=": "EQUALS",
        "(": "LPAREN",
        ")": "RPAREN",
    }
    while index < len(source):
        character = source[index]
        if character.isspace():
            if character == "\n":
                line += 1
                column = 1
            else:
                column += 1
            index += 1
            continue
        location = Location(line, column)
        kind = punctuation.get(character)
        if kind is not None:
            tokens.append(Token(cast(AnyTokenKind, kind), character, location))
            index += 1
            column += 1
            continue
        match = _INTEGER.match(source, index) or _WORD.match(source, index)
        if match is None:
            raise _syntax(
                location,
                "expected an identifier, integer, '=', '(', ')', whitespace, or end "
                f"of query; found {character!r}",
            )
        text = match.group(0)
        token_kind: AnyTokenKind = "INTEGER" if _INTEGER.fullmatch(text) else "WORD"
        tokens.append(Token(token_kind, text, location))
        width = len(text)
        index += width
        column += width
    tokens.append(Token("EOF", "", Location(line, column)))
    return tuple(tokens)


AnyTokenKind: TypeAlias = Literal[
    "WORD", "INTEGER", "EQUALS", "LPAREN", "RPAREN", "EOF"
]


class _Parser:
    def __init__(self, source: str) -> None:
        self.tokens = tokenize(source)
        self.index = 0

    @property
    def current(self) -> Token:
        return self.tokens[self.index]

    def advance(self) -> Token:
        token = self.current
        self.index += 1
        return token

    def accept_word(self, value: str) -> bool:
        if self.current.kind == "WORD" and self.current.text == value:
            self.advance()
            return True
        return False

    def expect_kind(self, kind: AnyTokenKind, label: str) -> Token:
        if self.current.kind != kind:
            actual = "end of query" if self.current.kind == "EOF" else repr(self.current.text)
            raise _syntax(self.current.location, f"expected {label}, found {actual}")
        return self.advance()

    def expect_word(self, value: str) -> Token:
        token = self.expect_kind("WORD", repr(value))
        if token.text != value:
            raise _syntax(token.location, f"expected {value!r}, found {token.text!r}")
        return token

    def finish(self) -> None:
        if self.current.kind != "EOF":
            raise _syntax(
                self.current.location,
                f"expected end of query, found {self.current.text!r}",
            )

    def predicate(self) -> Predicate:
        field = self.expect_kind("WORD", "a field name")
        self.expect_kind("EQUALS", "'='")
        value = self.expect_kind("WORD", "a field value")
        return Predicate(field.text, value.text)

    def parse(self) -> Query:
        verb = self.expect_kind("WORD", "FIND, COMPARE, SLICE, or TRACE")
        if verb.text == "FIND":
            query: Query = self.find()
        elif verb.text == "COMPARE":
            query = self.compare()
        elif verb.text == "SLICE":
            query = self.slice()
        elif verb.text == "TRACE":
            query = self.trace()
        else:
            raise _syntax(
                verb.location,
                f"expected FIND, COMPARE, SLICE, or TRACE, found {verb.text!r}",
            )
        self.finish()
        return query

    def find(self) -> FindQuery:
        entry_type = self.expect_kind("WORD", "an entry type")
        if entry_type.text not in _ENTRY_TYPES:
            raise _syntax(
                entry_type.location,
                "expected narrative, ritual, or calendar_custom, "
                f"found {entry_type.text!r}",
            )
        self.expect_word("WHERE")
        conditions = [self.predicate()]
        while self.accept_word("AND"):
            conditions.append(self.predicate())
        across_cultures = False
        if self.accept_word("ACROSS"):
            self.expect_word("cultures")
            across_cultures = True
        return FindQuery(entry_type.text, tuple(conditions), across_cultures)

    def compare(self) -> CompareQuery:
        target = self.expect_kind("WORD", "motif or ritual_feature")
        if target.text not in {"motif", "ritual_feature"}:
            raise _syntax(
                target.location,
                f"expected motif or ritual_feature, found {target.text!r}",
            )
        self.expect_kind("LPAREN", "'('")
        if target.text == "motif":
            code = self.expect_kind("WORD", "a motif code")
            if _MOTIF.fullmatch(code.text) is None:
                raise _syntax(
                    code.location,
                    f"expected a motif code such as A1010, found {code.text!r}",
                )
            self.expect_kind("RPAREN", "')'")
            self.expect_word("BY")
            self.expect_word("culture_area")
            return CompareQuery("motif", motif_code=code.text)
        feature = self.predicate()
        self.expect_kind("RPAREN", "')'")
        self.expect_word("BY")
        self.expect_word("culture_area")
        return CompareQuery("ritual_feature", feature=feature)

    def slice(self) -> SliceQuery:
        self.expect_word("year")
        self.expect_kind("EQUALS", "'='")
        year = self.expect_kind("INTEGER", "a signed integer year")
        mode: Literal["attested", "extant"] = "attested"
        if self.accept_word("mode"):
            self.expect_kind("EQUALS", "'='")
            mode_token = self.expect_kind("WORD", "attested or extant")
            if mode_token.text not in {"attested", "extant"}:
                raise _syntax(
                    mode_token.location,
                    f"expected attested or extant, found {mode_token.text!r}",
                )
            mode = cast(Literal["attested", "extant"], mode_token.text)
        show = None
        if self.accept_word("SHOW"):
            show = self.expect_kind("WORD", "a result block").text
        return SliceQuery(int(year.text), mode, show)

    def trace(self) -> TraceQuery:
        target = self.expect_kind("WORD", "motif or atu")
        if target.text not in {"motif", "atu"}:
            raise _syntax(
                target.location,
                f"expected motif or atu, found {target.text!r}",
            )
        self.expect_word("FROM")
        entry_id = self.expect_kind("WORD", "an entry ID")
        return TraceQuery(cast(Literal["motif", "atu"], target.text), entry_id.text)


def parse_query(source: str) -> Query:
    """Parse one complete query, rejecting every extension outside §9."""

    return _Parser(source).parse()
