"""Public release-index API.

Callers put ``halo/`` on ``sys.path`` and import this module. ``halo`` is not a
package. The format and the update live in ``ri_format`` and ``ri_update``.
This module adds no behavior.
"""
from __future__ import annotations

import ri_format
import ri_update

ReleaseIndex = ri_format.ReleaseIndex
capture = ri_format.capture
build_index = ri_format.build_index
load_index = ri_format.load_index
bind_records = ri_format.bind_records
select_sets = ri_format.select_sets
source_pins = ri_format.source_pins
encode_index = ri_format.encode_index
update = ri_update.update
load_completed = ri_update.load_completed
