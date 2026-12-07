import re
import pathlib

from simplepybtex.database import parse_string
from pydictionaria.sfm_lib import Entry
from pydictionaria.dataset import Dataset as BaseDataset

EID_PATTERN = re.compile('(?P<eid>TSE[0-9]+)')


def preprocess(entry):
    new = Entry()
    for marker, content in entry:
        if marker == 'sy':
            eids = [m.group('eid') for m in EID_PATTERN.finditer(content)]
            if eids:
                new.append(('sy', ' ; '.join(eids)))
            if EID_PATTERN.sub('', content).strip():
                new.append(('sydial', content))
        else:
            new.append((marker, content))
    return new


class Dataset(BaseDataset):
    dir = pathlib.Path(__file__).parent
    id = "tseltal"

    def cmd_makecldf(self, args):
        with self.cldf_log() as cldf_log:
            tables = self.process_sfm(self.get_sfm(preprocessor=preprocess), cldf_log)
            tables.media = list(self.media_catalog.iter_media_rows(self.md.language.id))
            self.media_catalog.add_derived_media_references(tables.senses)
            self.media_catalog.add_derived_media_references(tables.entries)
            self.media_catalog.add_derived_media_references(tables.examples)

            self.make_schema(args.writer.cldf, tables)

            tables.ensure_required_columns(args.writer.cldf, cldf_log)
            tables.remove_senseless_entries(cldf_log)

        self.add_properties(args.writer.cldf)
        args.writer.cldf.add_sources(parse_string(self.raw_dir.read('sources.bib'), 'bibtex'))
        args.writer.objects['LanguageTable'] = [self.md.language_row()]
        tables.write(args.writer)
